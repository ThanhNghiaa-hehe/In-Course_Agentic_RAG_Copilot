#include <iostream>
#include <vector>

// Hàm minh họa truyền con trỏ để thay đổi giá trị biến nguyên
void thayDoiGiaTri(int* ptr) {
    if (ptr != nullptr) {
        *ptr = 1000; // Gán giá trị mới qua con trỏ
    }
}

int main() {
    // Khai báo biến cơ bản
    int n = 100;
    
    // Gọi hàm thay đổi giá trị sử dụng địa chỉ (con trỏ)
    thayDoiGiaTri(&n);
    
    // Khai báo vector và duyệt sử dụng iterator
    std::vector<int> v = {3, 2, 6, 7, 8, 1};
    
    std::cout << "Gia tri sau khi doi qua con trỏ: " << n << std::endl;
    std::cout << "Cac phan tử trong vector: ";
    
    // Sử dụng iterator để duyệt vector
    for (auto it = v.begin(); it != v.end(); ++it) {
        std::cout << *it << " ";
    }
    std::cout << std::endl;
    
    return 0;
}
