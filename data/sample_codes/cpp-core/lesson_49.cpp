#include <iostream>

// Hàm phụ trợ kiểm tra tính chẵn lẻ sử dụng toán tử bit and
bool kiemTraSoChan(int n) {
    // Nếu bit cuối cùng là 0 thì là số chẵn (n & 1 == 0)
    return (n & 1) == 0;
}

int main() {
    int a = 8;
    
    // Toán tử dịch phải bit (Right Shift)
    // a >> 1 tương đương với a chia cho 2 mũ 1
    int ketQua = a >> 1;
    
    std::cout << "Gia tri sau khi dich phai: " << ketQua << std::endl;
    
    if (kiemTraSoChan(a)) {
        std::cout << a << " la so chan.\n";
    } else {
        std::cout << a << " la so le.\n";
    }
    
    return 0;
}
