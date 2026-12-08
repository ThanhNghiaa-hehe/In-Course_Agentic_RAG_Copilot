#include <iostream>
#include <utility>

// Hàm hiển thị cặp phần tử sử dụng std::pair
inlayPair(std::pair<int, int> p) {
    std::cout << "Thu nhat: " << p.first << ", Thu hai: " << p.second << std::endl;
}

int main() {
    // Khai bao pair luu tru cap gia tri
    std::pair<int, int> myPair = std::make_pair(10, 20);
    inlayPair(myPair);
    return 0;
}
