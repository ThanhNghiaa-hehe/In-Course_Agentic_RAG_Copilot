#include <iostream>
#include <vector>
#include <algorithm>

// Hàm in trạng thái mảng sau mỗi bước sắp xếp
void inTrangThai(const std::vector<int>& a, int buoc) {
    std::cout << "Bước " << buoc << ": ";
    for (int x : a) {
        std::cout << x << " ";
    }
    std::cout << "\n";
}

int main() {
    // Khởi tạo mảng bài tập sắp xếp đổi chỗ trực tiếp
    std::vector<int> a = {5, 7, 8, 2};
    int n = a.size();
    
    // Thuật toán đổi chỗ trực tiếp (Interchange Sort)
    for (int i = 0; i < n - 1; ++i) {
        for (int j = i + 1; j < n; ++j) {
            if (a[i] > a[j]) {
                std::swap(a[i], a[j]);
            }
        }
        inTrangThai(a, i + 1);
    }

    return 0;
}
