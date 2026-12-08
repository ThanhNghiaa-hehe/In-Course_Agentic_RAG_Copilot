#include <iostream>
#include <string>

using namespace std;

// Khai bao lop (class) SinhVien - kien thuc ve lap trinh huong doi tuong
class SinhVien {
private:
    // Cac thuoc tinh private de dam bao tinh dong goi
    string ma, ten, ngaySinh;
    double gpa;

public:
    // Ham tao (Constructor) co tham so de khoi tao doi tuong
    SinhVien(string m, string t, string ns, double d) {
        ma = m;
        ten = t;
        ngaySinh = ns;
        gpa = d;
    }

    // Ham getter de lay thong tin ten (truy cap gian tiep qua public)
    string getTen() {
        return ten;
    }

    // Phuong thuc hien thi thong tin doi tuong
    void hienThi() {
        cout << ma << " " << ten << " " << ngaySinh << " " << gpa << endl;
    }
};

int main() {
    // Khoi tao mot doi tuong (object) cu the tu lop SinhVien
    SinhVien sv1("SV001", "Nguyen Van A", "12/05/2005", 3.6);

    // Truy cap phuong thuc public de lay du lieu hoac hien thi
    cout << "Ten sinh vien: " << sv1.getTen() << endl;
    sv1.hienThi();

    return 0;
}
