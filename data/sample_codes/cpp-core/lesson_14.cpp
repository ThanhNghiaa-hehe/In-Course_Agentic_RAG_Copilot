#include <iostream>

// Hàm in ma trận 2 chiều theo hàng
void inMaTrang(int a[][3], int soHang) {
    for (int i = 0; i < soHang; i++) {
        for (int j = 0; j < 3; j++) {
            std::cout << a[i][j] << " ";
        }
        std::cout << "\n";
    }
}

int main() {
    // Khởi tạo mảng 2 chiều (ma trận) cơ bản
    int maTrang[2][3] = {
        {1, 2, 3},
        {4, 5, 6}
    };
    
    std::cout << "In ma tran 2 chieu:\n";
    inMaTrang(maTrang, 2);
    
    return 0;
}
