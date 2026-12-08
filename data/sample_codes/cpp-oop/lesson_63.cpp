#include <iostream>
#include <vector>
#include <string>
#include <algorithm>

using namespace std;

// Struct de quan ly thong tin nguoi choi theo yeu cau de thi PTIT
struct Player {
    string username, password, name, startTime, endTime;
    int totalMinutes;
};

// Ham tinh tong so phut tu dinh dang HH:MM de tinh thoi gian choi
int calculateDuration(string start, string end) {
    int h1 = stoi(start.substr(0, 2)), m1 = stoi(start.substr(3, 2));
    int h2 = stoi(end.substr(0, 2)), m2 = stoi(end.substr(3, 2));
    return (h2 * 60 + m2) - (h1 * 60 + m1);
}

// Comparator sap xep theo thoi gian choi giam dan, neu bang thi theo username
bool comparePlayers(const Player &a, const Player &b) {
    if (a.totalMinutes != b.totalMinutes) {
        return a.totalMinutes > b.totalMinutes;
    }
    return a.username < b.username;
}

int main() {
    // Minh hoa cach giai bai toan sap xep thoi gian trong de thi PTIT Test 4
    int n = 2;
    vector<Player> list(n);

    // Gia su nhap lieu cho 2 doi tuong
    list[0] = {"user01", "pass1", "Nguyen Van A", "08:00", "10:30", 0};
    list[1] = {"user02", "pass2", "Le Van B", "09:00", "12:45", 0};

    for (int i = 0; i < n; i++) {
        list[i].totalMinutes = calculateDuration(list[i].startTime, list[i].endTime);
    }

    // Su dung thuat toan sort voi comparator tuy chinh
    sort(list.begin(), list.end(), comparePlayers);

    for (const auto &p : list) {
        cout << p.username << " " << p.name << " " << p.totalMinutes << " phut" << endl;
    }

    return 0;
}
