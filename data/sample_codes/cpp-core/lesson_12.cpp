#include <iostream>
#include <algorithm>
#include <vector>

// Hàm tính hiệu nhỏ nhất giữa hai phần tử liên tiếp trong mảng đã sắp xếp
long long timHieuNhoNhat(std::vector<long long>& a, int n) {
    std::sort(a.begin(), a.end());
    long long res = -1;
    if (n >= 2) {
        res = a[1] - a[0];
        for (int i = 2; i < n; ++i) {
            res = std::min(res, a[i] - a[i - 1]);
        }
    }
    return res;
}

int main() {
    int n;
    if (!(std::cin >> n)) return 0;
    std::vector<long long> a(n);
    for (int i = 0; i < n; ++i) {
        std::cin >> a[i];
    }
    long long ketQua = timHieuNhoNhat(a, n);
    std::cout << ketQua << std::endl;
    return 0;
}
