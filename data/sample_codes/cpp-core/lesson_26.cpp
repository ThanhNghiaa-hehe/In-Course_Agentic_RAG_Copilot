#include <iostream>
#include <vector>
#include <algorithm>

// Hàm so sánh tùy chỉnh (comparator) để sắp xếp giảm dần
bool compareDescending(int a, int b) {
    // A đứng trước B và ta muốn A lớn hơn B
    return a > b;
}

int main() {
    // Khởi tạo mảng số nguyên
    std::vector<int> numbers = {10, 5, 20, 15, 8};

    // Sử dụng std::sort mặc định (tăng dần)
    std::sort(numbers.begin(), numbers.end());

    // Sử dụng std::sort kết hợp với comparator tùy chỉnh (giảm dần)
    std::sort(numbers.begin(), numbers.end(), compareDescending);

    // In kết quả ra màn hình
    for (int num : numbers) {
        std::cout << num << " ";
    }
    std::cout << std::endl;

    return 0;
}
