#include <iostream>

// Kiểm tra số nguyên tố cho bài tập mảng 2 chiều
bool laSoNguyenTo(int n) {
    if (n < 2) return false;
    for (int i = 2; i * i <= n; ++i) {
        if (n % i == 0) return false;
    }
    return true;
}

int main() {
    // Khởi tạo mảng 2 chiều mẫu kích thước 2x2
    int a[2][2] = {
        {2, 3},
        {4, 5}
    };
    
    int dem = 0;
    // Duyệt qua từng phần tử của mảng 2 chiều để đếm số nguyên tố
    for (int i = 0; i < 2; ++i) {
        for (int j = 0; j < 2; ++j) {
            if (laSoNguyenTo(a[i][j])) {
                dem++;
            }
        }
    }
    
    std::cout << "So luong so nguyen to trong ma tran: " << dem << std::endl;
    return 0;
}
