#include <iostream>
#include <map>
#include <string>
#include <vector>

using namespace std;

// Hàm giải quyết bài toán đếm tần suất xuất hiện của các số long long
// Sử dụng map để lưu trữ giá trị và số lần xuất hiện (tự động sắp xếp theo khóa)
void solveFrequency() {
    int n;
    if (!(cin >> n)) return;
    map<long long, int> counts;
    for (int i = 0; i < n; ++i) {
        long long x;
        cin >> x;
        counts[x]++;
    }
    // Duyệt map để in ra các phần tử và tần suất
    for (auto const& [val, freq] : counts) {
        cout << val << " " << freq << endl;
    }
}

// Hàm mô phỏng hệ thống quản lý username sử dụng map
// Nếu tên đã tồn tại thì thêm số thứ tự vào sau
void solveUsernameSystem() {
    int n;
    if (!(cin >> n)) return;
    map<string, int> database;
    for (int i = 0; i < n; ++i) {
        string username;
        cin >> username;
        if (database.find(username) == database.end()) {
            cout << "OK" << endl;
            database[username] = 1;
        } else {
            // In ra username kèm theo số lần đã xuất hiện trước đó
            cout << username << database[username] << endl;
            database[username]++;
        }
    }
}

int main() {
    // Bài tập áp dụng Set và Map trong C++
    // Tùy vào yêu cầu bài toán để chọn cấu trúc dữ liệu phù hợp
    
    // solveFrequency();
    // solveUsernameSystem();

    return 0;
}
