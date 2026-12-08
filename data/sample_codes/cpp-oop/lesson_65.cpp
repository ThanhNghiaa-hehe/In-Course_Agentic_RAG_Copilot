#include <iostream>
#include <vector>

// Hàm tính thừa số nguyên tố phục vụ cho bài toán cuối kỳ
void phanTichThuaSoNguyenTo(int n) {
    std::cout << "Thua so nguyen to cua " << n << ": ";
    for (int i = 2; i * i <= n; i++) {
        while (n % i == 0) {
            std::cout << i << " ";
            n /= i;
        }
    }
    if (n > 1) {
        std::cout << n;
    }
    std::cout << std::endl;
}

int main() {
    // Nhập số lượng phần tử kiểm tra đề cuối kỳ
    int n = 20;
    phanTichThuaSoNguyenTo(n);

    // Sử dụng vector quản lý danh sách
    std::vector<int> danhSach = {2, 3, 5, 7, 11, 13, 17, 19};
    std::cout << "Kich thuoc vector: " << danhSach.size() << std::endl;

    return 0;
}
