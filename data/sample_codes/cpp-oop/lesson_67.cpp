#include <iostream>
#include <vector>

// Hàm phụ trợ in mảng dùng vòng lặp range-based for
void inMang(const std::vector<int>& arr) {
    // Duyệt qua từng phần tử trong mảng bằng range based for
    for (int x : arr) {
        std::cout << x << " ";
    }
    std::cout << "\n";
}

int main() {
    // Khởi tạo mảng 1 chiều với các phần tử
    std::vector<int> arr = {3, 1, 2, 5, 8, 9};
    
    std::cout << "Cac phan tu trong mang la: ";
    inMang(arr);
    
    return 0;
}
