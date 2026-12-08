#include <iostream>

// Hàm tính giai thừa sử dụng kỹ thuật đệ quy
long long tinhGiaiThua(int n) {
    // 1. Điều kiện dừng (Base case)
    if (n <= 1) {
        return 1;
    }
    // 2. Công thức truy hồi (Recursive step)
    return n * tinhGiaiThua(n - 1);
}

int main() {
    int n = 5;
    std::cout << "Giai thua cua " << n << " la: " << tinhGiaiThua(n) << std::endl;
    return 0;
}
