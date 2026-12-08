#include <iostream>
#include <vector>

// Hàm hiển thị vector sử dụng iterator
void printVector(const std::vector<int>& v) {
    for (auto it = v.begin(); it != v.end(); ++it) {
        std::cout << *it << " ";
    }
    std::cout << "\n";
}

int main() {
    // Khai báo vector và thêm phần tử
    std::vector<int> v;
    v.push_back(10);
    v.push_back(20);
    v.push_back(30);

    // Sử dụng iterator để duyệt và in phần tử
    std::cout << "Cac phan tu trong vector: ";
    printVector(v);

    // Kiểm tra và xóa phần tử cuối bằng pop_back
    if (!v.empty()) {
        v.pop_back();
    }

    std::cout << "Sau khi pop_back: ";
    printVector(v);

    return 0;
}
