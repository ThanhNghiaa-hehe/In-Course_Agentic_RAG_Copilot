#include <iostream>
#include <string>
#include <vector>
#include <algorithm>

using namespace std;

// Cấu trúc lưu thông tin đội bóng để thực hiện sắp xếp theo yêu cầu đề thi
struct DoiBong {
    string ten;
    int diem;
    int hieuSo;

    DoiBong(string t, int d, int h) : ten(t), diem(d), hieuSo(h) {}
};

// Hàm so sánh (comparator) để sắp xếp giảm dần theo điểm và hiệu số
bool compareTeams(const DoiBong& a, const DoiBong& b) {
    if (a.diem != b.diem) {
        return a.diem > b.diem; // Ưu tiên đội có điểm cao hơn
    }
    return a.hieuSo > b.hieuSo; // Nếu bằng điểm, xét hiệu số bàn thắng
}

int main() {
    // Giả lập danh sách đội bóng sau khi xử lý xâu từ input
    vector<DoiBong> danhSach;
    danhSach.push_back(DoiBong("Ha Lan", 7, 4));
    danhSach.push_back(DoiBong("My", 5, 1));
    danhSach.push_back(DoiBong("Senegal", 7, 2));

    // Sử dụng thuật toán sort với comparator tùy biến
    sort(danhSach.begin(), danhSach.end(), compareTeams);

    // In kết quả bảng xếp hạng
    for (const auto& team : danhSach) {
        cout << team.ten << " " << team.diem << " " << team.hieuSo << endl;
    }

    return 0;
}
