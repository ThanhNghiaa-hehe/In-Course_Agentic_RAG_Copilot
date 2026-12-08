#include <iostream>
#include <string>
#include <iomanip>
#include <vector>
#include <algorithm>

using namespace std;

// Hàm kiểm tra số nhị phân chia hết cho 5 sử dụng số dư (modulo)
// Tránh tràn số khi chuyển từ nhị phân sang thập phân
bool checkDivisibleBy5(string s) {
    int remainder = 0;
    for (char bit : s) {
        // Công thức: số mới = (số cũ * 2 + bit) % 5
        remainder = (remainder * 2 + (bit - '0')) % 5;
    }
    return remainder == 0;
}

// Cấu trúc SinhVien để quản lý thông tin theo yêu cầu đề thi PTIT
struct SinhVien {
    string ma, ten, ngaySinh, lop;
    double gpa;

    // Hàm in thông tin sinh viên với định dạng 2 chữ số thập phân cho GPA
    void inThongTin() {
        cout << ma << " " << ten << " " << lop << " " << ngaySinh << " ";
        cout << fixed << setprecision(2) << gpa << endl;
    }
};

int main() {
    // Minh họa xử lý bài toán số nhị phân chia hết cho 5
    string binaryStr = "1010"; // Số 10 trong hệ thập phân
    if (checkDivisibleBy5(binaryStr)) {
        // cout << "Chia het cho 5" << endl;
    }

    // Minh họa khởi tạo và in thông tin sinh viên
    // Trong thực tế sẽ dùng cin.ignore() để xử lý trôi lệnh khi nhập chuỗi
    SinhVien sv = {"B24DCCN001", "Nguyen Van A", "20/10/2005", "D24CQCN01-B", 3.5};
    sv.inThongTin();

    return 0;
}
