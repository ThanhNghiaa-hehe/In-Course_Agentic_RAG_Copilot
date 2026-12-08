#include <iostream>
#include <vector>
#include <algorithm>

// Hàm phụ trợ minh họa cách dùng lower_bound và upper_bound nâng cao trên vector
void timKiemNhiPhanNangCao(const std::vector<int>& a, int x) {
    // Sử dụng lower_bound để tìm phần tử đầu tiên lớn hơn hoặc bằng x
    auto it_lower = std::lower_bound(a.begin(), a.end(), x);
    // Sử dụng upper_bound để tìm phần tử đầu tiên lớn hơn x
    auto it_upper = std::upper_bound(a.begin(), a.end(), x);

    if (it_lower != a.end()) {
        std::cout << "Lower bound của " << x << " tại vị trí: " << (it_lower - a.begin()) << "\n";
    } else {
        std::cout << "Không tìm thấy lower bound\n";
    }

    if (it_upper != a.end()) {
        std::cout << "Upper bound của " << x << " tại vị trí: " << (it_upper - a.begin()) << "\n";
    } else {
        std::cout << "Không tìm thấy upper bound\n";
    }
}

int main() {
    // Khởi tạo mảng đã sắp xếp để dùng tìm kiếm nhị phân
    std::vector<int> a = {1, 2, 4, 4, 4, 7, 9};
    int x = 4;
    
    // Gọi hàm thực thi
    timKiemNhiPhanNangCao(a, x);
    
    return 0;
}
