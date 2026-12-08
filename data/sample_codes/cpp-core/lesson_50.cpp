#include <iostream>
#include <string>

// Khai báo kiểu cấu trúc SinhVien lưu thông tin cơ bản
struct SinhVien {
    std::string ma_sv;
    std::string ten;
    double gpa;

    // Hàm thành viên để hiển thị thông tin sinh viên
    void hien_thi() {
        std::cout << "Ma SV: " << ma_sv << ", Ten: " << ten << ", GPA: " << gpa << std::endl;
    }
};

int main() {
    // Khởi tạo biến cấu trúc SinhVien và gán giá trị
    SinhVien x;
    x.ma_sv = "SV001";
    x.ten = "Nguyen Van A";
    x.gpa = 3.5;

    // Gọi phương thức hiển thị thông tin từ struct
    x.hien_thi();

    return 0;
}
