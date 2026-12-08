#include <iostream>

// Hàm tính lũy thừa nhị phân tính a mũ b với số nguyên dương
long long power(long long a, long long b) {
    long long res = 1;
    a %= 1000000007;
    while (b > 0) {
        if (b & 1) res = (res * a) % 1000000007;
        a = (a * a) % 1000000007;
        b >>= 1;
    }
    return res;
}

int main() {
    // Khởi tạo cơ số và số mũ cho bài toán lý thuyết số
    long long a = 2, b = 10;
    std::cout << "Ket qua luy thua nhi phan: " << power(a, b) << std::endl;
    return 0;
}
