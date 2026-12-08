#include <iostream>
#include <vector>

// Hàm tính mảng cộng dồn 1 chiều (Prefix Sum 1D)
std::vector<int> tinhPrefixSum1D(const std::vector<int>& a) {
    int n = a.size();
    std::vector<int> pref(n + 1, 0);
    for (int i = 0; i < n; ++i) {
        pref[i + 1] = pref[i] + a[i];
    }
    return pref;
}

int main() {
    // Khởi tạo mảng ban đầu
    std::vector<int> a = {2, 3, 3, 5, 6, 4, 1};
    
    // Gọi hàm tính mảng cộng dồn
    std::vector<int> pref = tinhPrefixSum1D(a);
    
    // Truy vấn tổng từ chỉ số left tới right (giả sử 1-based)
    int l = 1, r = 4;
    int tong = pref[r] - pref[l - 1];
    
    std::cout << "Tong tu " << l << " den " << r << " la: " << tong << std::endl;
    return 0;
}
