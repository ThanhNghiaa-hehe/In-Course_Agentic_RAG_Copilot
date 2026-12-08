#include <iostream>
#include <string>
#include <vector>

// Hàm phụ trợ đếm số kí tự khác nhau trong xâu con
int demKyTuKhacNhau(const std::string& s) {
    int dem = 0;
    int danhDau[256] = {0};
    for (char c : s) {
        if (danhDau[(unsigned char)c] == 0) {
            danhDau[(unsigned char)c] = 1;
            dem++;
        }
    }
    return dem;
}

int main() {
    // Chữa bài tập xâu ký tự và đếm xâu con
    std::string s;
    if (std::cin >> s) {
        int ketQua = demKyTuKhacNhau(s);
        std::cout << "So ky tu khac nhau: " << ketQua << std::endl;
    }
    return 0;
}
