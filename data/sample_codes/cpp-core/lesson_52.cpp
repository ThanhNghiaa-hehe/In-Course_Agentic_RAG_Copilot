#include <iostream>
#include <string>
#include <vector>

// Khai báo cấu trúc SinhVien để quản lý thông tin
struct SinhVien {
    std::string maSV;
    std::string hoTen;
    double gpa;
};

// Hàm nhập thông tin cho một sinh viên dùng tham chiếu
void nhapSinhVien(SinhVien &sv) {
    std::cout << "Nhap ma SV: ";
    std::cin >> sv.maSV;
    std::cin.ignore();
    std::cout << "Nhap ho ten: ";
    std::getline(std::cin, sv.hoTen);
    std::cout << "Nhap GPA: ";
    std::cin >> sv.gpa;
}

int main() {
    int n = 0;
    std::cout << "Nhap so luong sinh vien: ";
    std::cin >> n;
    
    std::vector<SinhVien> danhSach(n);
    for (int i = 0; i < n; ++i) {
        std::cout << "\nNhap thong tin sinh vien thu " << i + 1 << ":\n";
        nhapSinhVien(danhSach[i]);
    }
    
    std::cout << "\nDanh sach sinh vien da nhap xong.\n";
    return 0;
}
