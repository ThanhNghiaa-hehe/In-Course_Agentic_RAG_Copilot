#include <iostream>
#include <string>
#include <iomanip>

using namespace std;

// Định nghĩa cấu trúc sinh viên: tên, ngày sinh (chuỗi), và điểm 3 môn [546s]
struct SinhVien {
    string ten;
    string ngaySinh;
    double diemA, diemB, diemC;
    double gpa;
};

// Hàm nhập thông tin sinh viên, sử dụng getline cho tên [858s]
void nhap(SinhVien &sv) {
    getline(cin, sv.ten);
    cin >> sv.ngaySinh;
    cin >> sv.diemA >> sv.diemB >> sv.diemC;
    sv.gpa = (sv.diemA + sv.diemB + sv.diemC) / 3.0;
    cin.ignore(); // Xóa bộ nhớ đệm để tránh trôi lệnh getline tiếp theo
}

// Hàm in thông tin sinh viên, sử dụng định dạng số thực [1138s]
void in(SinhVien sv) {
    cout << "Ten: " << sv.ten << " | Ngay sinh: " << sv.ngaySinh << " | ";
    // Sử dụng fixed và setprecision để in điểm GPA chuẩn xác
    cout << "GPA: " << fixed << setprecision(2) << sv.gpa << endl;
}

int main() {
    SinhVien ds[10];
    int n = 0;
    // Đọc dữ liệu từ luồng vào cho đến khi hết [1694s]
    if (cin >> n) {
        cin.ignore();
        for (int i = 0; i < n; i++) {
            nhap(ds[i]);
        }
        for (int i = 0; i < n; i++) {
            in(ds[i]);
        }
    }
    return 0;
}
