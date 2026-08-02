#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <map>
#include <algorithm>
#include <iomanip>
#include <functional>

using namespace std;

// ─── Simple SHA-256-like hash (djb2 for demo; replace with bcrypt in production) ───
string hashPassword(const string& password) {
    unsigned long hash = 5381;
    for (char c : password)
        hash = ((hash << 5) + hash) + c;
    ostringstream oss;
    oss << hex << setw(16) << setfill('0') << hash;
    return oss.str();
}

// ─── Data Structures ────────────────────────────────────────────────────────────
struct Room {
    string building;
    string roomId;
    string description;
    int capacity;
};

struct Booking {
    string building;
    string roomId;
    string username;
    int startTime;  // hour in 24h format
    int endTime;
    string date;    // YYYY-MM-DD
    string purpose;
};

struct User {
    string username;
    string passwordHash;
    string role; // "admin" or "user"
    string email;
};

// ─── Global State ───────────────────────────────────────────────────────────────
vector<Room>    rooms;
vector<Booking> bookings;
vector<User>    users;
string          currentUser;
string          currentRole;

// ─── JSON Helpers (minimal hand-rolled) ────────────────────────────────────────
string escapeJson(const string& s) {
    string out;
    for (char c : s) {
        if (c == '"')  out += "\\\"";
        else if (c == '\\') out += "\\\\";
        else out += c;
    }
    return out;
}

string unescapeJson(const string& s) {
    string out;
    for (size_t i = 0; i < s.size(); i++) {
        if (s[i] == '\\' && i+1 < s.size()) {
            if (s[i+1] == '"')  { out += '"';  i++; }
            else if (s[i+1] == '\\') { out += '\\'; i++; }
            else out += s[i];
        } else out += s[i];
    }
    return out;
}

string extractField(const string& json, const string& key) {
    string search = "\"" + key + "\":";
    size_t pos = json.find(search);
    if (pos == string::npos) return "";
    pos += search.size();
    while (pos < json.size() && json[pos] == ' ') pos++;
    if (json[pos] == '"') {
        pos++;
        string val;
        while (pos < json.size() && json[pos] != '"') {
            if (json[pos] == '\\' && pos+1 < json.size()) {
                pos++;
                if (json[pos] == '"') val += '"';
                else if (json[pos] == '\\') val += '\\';
            } else val += json[pos];
            pos++;
        }
        return val;
    } else {
        string val;
        while (pos < json.size() && json[pos] != ',' && json[pos] != '}') val += json[pos++];
        return val;
    }
}

// ─── Persistence ────────────────────────────────────────────────────────────────
void saveData() {
    // Save rooms
    {
        ofstream f("rooms.json");
        f << "[\n";
        for (size_t i = 0; i < rooms.size(); i++) {
            f << "  {\"building\":\"" << escapeJson(rooms[i].building)
              << "\",\"roomId\":\"" << escapeJson(rooms[i].roomId)
              << "\",\"description\":\"" << escapeJson(rooms[i].description)
              << "\",\"capacity\":" << rooms[i].capacity << "}";
            if (i+1 < rooms.size()) f << ",";
            f << "\n";
        }
        f << "]\n";
    }
    // Save bookings
    {
        ofstream f("bookings.json");
        f << "[\n";
        for (size_t i = 0; i < bookings.size(); i++) {
            f << "  {\"building\":\"" << escapeJson(bookings[i].building)
              << "\",\"roomId\":\"" << escapeJson(bookings[i].roomId)
              << "\",\"username\":\"" << escapeJson(bookings[i].username)
              << "\",\"startTime\":" << bookings[i].startTime
              << ",\"endTime\":" << bookings[i].endTime
              << ",\"date\":\"" << escapeJson(bookings[i].date)
              << "\",\"purpose\":\"" << escapeJson(bookings[i].purpose) << "\"}";
            if (i+1 < bookings.size()) f << ",";
            f << "\n";
        }
        f << "]\n";
    }
    // Save users
    {
        ofstream f("users.json");
        f << "[\n";
        for (size_t i = 0; i < users.size(); i++) {
            f << "  {\"username\":\"" << escapeJson(users[i].username)
              << "\",\"passwordHash\":\"" << escapeJson(users[i].passwordHash)
              << "\",\"role\":\"" << escapeJson(users[i].role)
              << "\",\"email\":\"" << escapeJson(users[i].email) << "\"}";
            if (i+1 < users.size()) f << ",";
            f << "\n";
        }
        f << "]\n";
    }
}

vector<string> splitJsonArray(const string& json) {
    vector<string> items;
    int depth = 0;
    string cur;
    bool inStr = false;
    for (size_t i = 0; i < json.size(); i++) {
        char c = json[i];
        if (c == '"' && (i == 0 || json[i-1] != '\\')) inStr = !inStr;
        if (!inStr) {
            if (c == '{') { depth++; cur += c; }
            else if (c == '}') { depth--; cur += c; if (depth == 0) { items.push_back(cur); cur = ""; } }
            else cur += c;
        } else cur += c;
    }
    return items;
}

void loadData() {
    // Load users
    {
        ifstream f("users.json");
        if (f.is_open()) {
            string content((istreambuf_iterator<char>(f)), istreambuf_iterator<char>());
            auto items = splitJsonArray(content);
            for (auto& item : items) {
                User u;
                u.username     = extractField(item, "username");
                u.passwordHash = extractField(item, "passwordHash");
                u.role         = extractField(item, "role");
                u.email        = extractField(item, "email");
                if (!u.username.empty()) users.push_back(u);
            }
        } else {
            // Seed default accounts
            users.push_back({"admin",    hashPassword("admin@123"), "admin", "admin@iittp.ac.in"});
            users.push_back({"student1", hashPassword("user@123"),  "user",  "student1@iittp.ac.in"});
            saveData();
        }
    }
    // Load rooms
    {
        ifstream f("rooms.json");
        if (f.is_open()) {
            string content((istreambuf_iterator<char>(f)), istreambuf_iterator<char>());
            auto items = splitJsonArray(content);
            for (auto& item : items) {
                Room r;
                r.building   = extractField(item, "building");
                r.roomId     = extractField(item, "roomId");
                r.description= extractField(item, "description");
                r.capacity   = stoi(extractField(item, "capacity").empty() ? "0" : extractField(item, "capacity"));
                if (!r.building.empty()) rooms.push_back(r);
            }
        }
    }
    // Load bookings
    {
        ifstream f("bookings.json");
        if (f.is_open()) {
            string content((istreambuf_iterator<char>(f)), istreambuf_iterator<char>());
            auto items = splitJsonArray(content);
            for (auto& item : items) {
                Booking b;
                b.building  = extractField(item, "building");
                b.roomId    = extractField(item, "roomId");
                b.username  = extractField(item, "username");
                b.startTime = stoi(extractField(item, "startTime").empty() ? "0" : extractField(item, "startTime"));
                b.endTime   = stoi(extractField(item, "endTime").empty() ? "0"   : extractField(item, "endTime"));
                b.date      = extractField(item, "date");
                b.purpose   = extractField(item, "purpose");
                if (!b.building.empty()) bookings.push_back(b);
            }
        }
    }
}

// ─── Auth ────────────────────────────────────────────────────────────────────────
bool login(const string& username, const string& password) {
    string hash = hashPassword(password);
    for (auto& u : users) {
        if (u.username == username && u.passwordHash == hash) {
            currentUser = u.username;
            currentRole = u.role;
            return true;
        }
    }
    return false;
}

void logout() {
    currentUser = "";
    currentRole = "";
}

bool registerUser(const string& username, const string& password, const string& email) {
    for (auto& u : users)
        if (u.username == username) return false;
    users.push_back({username, hashPassword(password), "user", email});
    saveData();
    return true;
}

// ─── Room Management ─────────────────────────────────────────────────────────────
bool addRoom(const string& building, const string& roomId, const string& desc, int capacity) {
    for (auto& r : rooms)
        if (r.building == building && r.roomId == roomId) return false;
    rooms.push_back({building, roomId, desc, capacity});
    saveData();
    return true;
}

bool removeRoom(const string& building, const string& roomId) {
    auto it = remove_if(rooms.begin(), rooms.end(), [&](const Room& r){
        return r.building == building && r.roomId == roomId;
    });
    if (it == rooms.end()) return false;
    rooms.erase(it, rooms.end());
    // Remove associated bookings
    bookings.erase(remove_if(bookings.begin(), bookings.end(), [&](const Booking& b){
        return b.building == building && b.roomId == roomId;
    }), bookings.end());
    saveData();
    return true;
}

// ─── Booking ─────────────────────────────────────────────────────────────────────
bool roomExists(const string& building, const string& roomId) {
    for (auto& r : rooms)
        if (r.building == building && r.roomId == roomId) return true;
    return false;
}

bool hasConflict(const string& building, const string& roomId,
                 const string& date, int startTime, int endTime) {
    for (auto& b : bookings) {
        if (b.building == building && b.roomId == roomId && b.date == date) {
            // Overlap: not (endTime <= b.startTime || startTime >= b.endTime)
            if (!(endTime <= b.startTime || startTime >= b.endTime))
                return true;
        }
    }
    return false;
}

string reserveRoom(const string& building, const string& roomId,
                   const string& date, int startTime, int endTime,
                   const string& purpose) {
    if (!roomExists(building, roomId))
        return "ERROR:Room does not exist";
    if (startTime < 0 || endTime > 24 || startTime >= endTime)
        return "ERROR:Invalid time range (use 0-24, start < end)";
    if (hasConflict(building, roomId, date, startTime, endTime))
        return "ERROR:Time slot conflict - room already booked";
    bookings.push_back({building, roomId, currentUser, startTime, endTime, date, purpose});
    saveData();
    return "OK:Booking confirmed";
}

string cancelBooking(const string& building, const string& roomId,
                     const string& date, int startTime) {
    for (auto it = bookings.begin(); it != bookings.end(); ++it) {
        if (it->building == building && it->roomId == roomId &&
            it->date == date && it->startTime == startTime &&
            (currentRole == "admin" || it->username == currentUser)) {
            bookings.erase(it);
            saveData();
            return "OK:Booking cancelled";
        }
    }
    return "ERROR:Booking not found or not authorized";
}

// ─── Display Helpers ─────────────────────────────────────────────────────────────
void listRooms() {
    if (rooms.empty()) { cout << "INFO:No rooms available\n"; return; }
    for (auto& r : rooms)
        cout << "ROOM:" << r.building << "|" << r.roomId << "|"
             << r.description << "|" << r.capacity << "\n";
}

void listBookings(const string& filterDate = "") {
    bool found = false;
    for (auto& b : bookings) {
        if (!filterDate.empty() && b.date != filterDate) continue;
        if (currentRole != "admin" && b.username != currentUser) continue;
        cout << "BOOKING:" << b.building << "|" << b.roomId << "|"
             << b.username << "|" << b.date << "|"
             << b.startTime << "|" << b.endTime << "|" << b.purpose << "\n";
        found = true;
    }
    if (!found) cout << "INFO:No bookings found\n";
}

void listAllBookingsAdmin() {
    if (bookings.empty()) { cout << "INFO:No bookings\n"; return; }
    for (auto& b : bookings)
        cout << "BOOKING:" << b.building << "|" << b.roomId << "|"
             << b.username << "|" << b.date << "|"
             << b.startTime << "|" << b.endTime << "|" << b.purpose << "\n";
}

void listUsers() {
    for (auto& u : users)
        cout << "USER:" << u.username << "|" << u.role << "|" << u.email << "\n";
}

// ─── Command Parser ───────────────────────────────────────────────────────────────
// Protocol: one command per line, pipe-separated fields
// Commands:
//   LOGIN|username|password
//   LOGOUT
//   REGISTER|username|password|email
//   ADD_ROOM|building|roomId|description|capacity
//   REMOVE_ROOM|building|roomId
//   RESERVE|building|roomId|date|startTime|endTime|purpose
//   CANCEL|building|roomId|date|startTime
//   LIST_ROOMS
//   LIST_BOOKINGS[|date]
//   LIST_ALL_BOOKINGS   (admin only)
//   LIST_USERS          (admin only)
//   WHOAMI
//   EXIT

vector<string> splitPipe(const string& s) {
    vector<string> parts;
    stringstream ss(s);
    string token;
    while (getline(ss, token, '|'))
        parts.push_back(token);
    return parts;
}

int main() {
    loadData();
    cout << "READY\n";
    cout.flush();

    string line;
    while (getline(cin, line)) {
        if (line.empty()) { cout.flush(); continue; }
        auto parts = splitPipe(line);
        string cmd = parts[0];

        if (cmd == "EXIT") {
            cout << "BYE\n"; cout.flush(); break;

        } else if (cmd == "LOGIN") {
            if (parts.size() < 3) { cout << "ERROR:Usage LOGIN|user|pass\n"; }
            else if (login(parts[1], parts[2]))
                cout << "OK:Logged in as " << currentUser << " [" << currentRole << "]\n";
            else
                cout << "ERROR:Invalid username or password\n";

        } else if (cmd == "LOGOUT") {
            logout();
            cout << "OK:Logged out\n";

        } else if (cmd == "REGISTER") {
            if (parts.size() < 4) { cout << "ERROR:Usage REGISTER|user|pass|email\n"; }
            else if (registerUser(parts[1], parts[2], parts[3]))
                cout << "OK:Account created for " << parts[1] << "\n";
            else
                cout << "ERROR:Username already exists\n";

        } else if (cmd == "ADD_ROOM") {
            if (currentRole != "admin") { cout << "ERROR:Admin access required\n"; }
            else if (parts.size() < 5) { cout << "ERROR:Usage ADD_ROOM|building|roomId|desc|capacity\n"; }
            else {
                int cap = stoi(parts[4]);
                if (addRoom(parts[1], parts[2], parts[3], cap))
                    cout << "OK:Room added\n";
                else
                    cout << "ERROR:Room already exists\n";
            }

        } else if (cmd == "REMOVE_ROOM") {
            if (currentRole != "admin") { cout << "ERROR:Admin access required\n"; }
            else if (parts.size() < 3) { cout << "ERROR:Usage REMOVE_ROOM|building|roomId\n"; }
            else if (removeRoom(parts[1], parts[2]))
                cout << "OK:Room removed\n";
            else
                cout << "ERROR:Room not found\n";

        } else if (cmd == "RESERVE") {
            if (currentUser.empty()) { cout << "ERROR:Please login first\n"; }
            else if (parts.size() < 7) { cout << "ERROR:Usage RESERVE|building|roomId|date|start|end|purpose\n"; }
            else {
                int start = stoi(parts[4]), end = stoi(parts[5]);
                cout << reserveRoom(parts[1], parts[2], parts[3], start, end, parts[6]) << "\n";
            }

        } else if (cmd == "CANCEL") {
            if (currentUser.empty()) { cout << "ERROR:Please login first\n"; }
            else if (parts.size() < 5) { cout << "ERROR:Usage CANCEL|building|roomId|date|startTime\n"; }
            else {
                int start = stoi(parts[4]);
                cout << cancelBooking(parts[1], parts[2], parts[3], start) << "\n";
            }

        } else if (cmd == "LIST_ROOMS") {
            listRooms();

        } else if (cmd == "LIST_BOOKINGS") {
            string date = (parts.size() > 1) ? parts[1] : "";
            listBookings(date);

        } else if (cmd == "LIST_ALL_BOOKINGS") {
            if (currentRole != "admin") cout << "ERROR:Admin access required\n";
            else listAllBookingsAdmin();

        } else if (cmd == "LIST_USERS") {
            if (currentRole != "admin") cout << "ERROR:Admin access required\n";
            else listUsers();

        } else if (cmd == "WHOAMI") {
            if (currentUser.empty()) cout << "INFO:Not logged in\n";
            else cout << "INFO:" << currentUser << " [" << currentRole << "]\n";

        } else {
            cout << "ERROR:Unknown command: " << cmd << "\n";
        }

        cout.flush();
    }
    return 0;
}
