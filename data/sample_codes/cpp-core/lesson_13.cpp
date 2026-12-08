#include <iostream>
#include <vector>

// Hàm phụ trợ tính ước chung lớn nhất (UCLN) dùng cho bài toán mảng 1 chiều
int timUCLN(int a, int b) {
    while (b != 0) {
        int temp = b;
        b = a % b;
        a = temp;
    }
    return a;
}

int main() {
    // Khởi tạo mảng 1 chiều ví dụ để minh họa bài tập mảng 1 chiều phần 2
    int n = 5;
    std::vector<int> a = {12, 18, 24, 30, 36};
    
    // Kiểm tra và tìm UCLN của 2 phần tử đầu tiên trong mảng
    if (n >= 2) {
        int ketQua = timUCLN(a[0], a[1]);
        std::cout << "UCLN cua 2 phan tu dau tien la: " << ketQua << std::endl;
    }
    
    return 0;
}
