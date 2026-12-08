#include <iostream>
#include <vector>
#include <algorithm>
#include <numeric>

// Hàm phụ trợ in các phần tử của mảng
void inMang(int a[], int n) {
    for (int i = 0; i < n; i++) {
        std::cout << a[i] << " ";
    }
    std::cout << std::endl;
}

int main() {
    // Khởi tạo mảng ban đầu
    int a[] = {5, 2, 9, 1, 5, 6};
    int n = sizeof(a) / sizeof(a[0]);

    // Sử dụng thuật toán sort từ thư viện algorithm để sắp xếp tăng dần
    std::sort(a, a + n);

    std::cout << "Mang sau khi sap xep tang dan: ";
    inMang(a, n);

    // Sử dụng hàm binary_search để tìm kiếm phần tử trong mảng đã sắp xếp
    int timKiem = 5;
    bool co = std::binary_search(a, a + n, timKiem);
    
    if (co) {
        std::cout << "Tim thay phan tử " << timKiem << " trong mang!\n";
    } else {
        std::cout << "Khong tim thay!\n";
    }

    return 0;
}
