#include <iostream>

// Hàm kiểm tra số nguyên tố cơ bản sử dụng căn bậc hai của n
bool kiemTraNguyenTo(long long n) {
    if (n < 2) return false;
    for (long long i = 2; i * i <= n; ++i) {
        if (n % i == 0) {
            return false;
        }
    }
    return true;
}

int main() {
    long long n = 29;
    if (kiemTraNguyenTo(n)) {
        std::cout << "Yes" << std::endl;
    } else {
        std::cout << "No" << std::endl;
    }
    return 0;
}
