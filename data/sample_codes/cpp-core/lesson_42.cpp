#include <iostream>
#include <string>

// Hàm sinh xâu nhị phân kế tiếp dùng trên kiểu string
void sinhXauNhiPhanKeTiep(std::string &s) {
    int n = s.length();
    int i = n - 1;
    
    // Tìm phần tử '0' đầu tiên tính từ cuối lên
    while (i >= 0 && s[i] == '1') {
        s[i] = '0';
        i--;
    }
    
    // Nếu chưa phải cấu hình cuối cùng
    if (i >= 0) {
        s[i] = '1';
    }
}

int main() {
    // Khởi tạo xâu nhị phân ban đầu
    std::string s;
    std::cout << "Nhap xau nhi phan: ";
    if (std::cin >> s) {
        sinhXauNhiPhanKeTiep(s);
        std::cout << "Xau nhi phan ke tiep la: " << s << std::endl;
    }
    return 0;
}
