#include <iostream>

// Hàm tính số Fibonacci bằng kỹ thuật đệ quy có cây đệ quy
int tinhFibonacci(int n) {
    // Điểm dừng của đệ quy
    if (n <= 1) {
        return n;
    }
    // Cây đệ quy phát triển thành hai nhánh
    return tinhFibonacci(n - 1) + tinhFibonacci(n - 2);
}

int main() {
    int n = 6;
    std::cout << "Gia tri Fibonacci cua " << n << " la: " << tinhFibonacci(n) << std::endl;
    return 0;
}
