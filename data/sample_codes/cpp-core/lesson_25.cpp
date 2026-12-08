#include <iostream>
#include <vector>
#include <algorithm>

using namespace std;

/**
 * Ham thuc hien thuat toan tim kiem nhi phan (Binary Search) thu cong.
 * Mang dau vao bat buoc phai duoc sap xep tang dan.
 */
bool manualBinarySearch(int a[], int n, int x) {
    int left = 0, right = n - 1;
    while (left <= right) {
        // Tinh chi so o giua de chia doi pham vi tim kiem
        int mid = left + (right - left) / 2;
        if (a[mid] == x) {
            return true; // Tim thay phan tu
        } else if (a[mid] < x) {
            left = mid + 1; // Tim o nua ben phai
        } else {
            right = mid - 1; // Tim o nua ben trai
        }
    }
    return false;
}

int main() {
    // Mang da duoc sap xep de ap dung tim kiem nhi phan
    int a[] = {1, 2, 3, 3, 4, 6, 7};
    int n = sizeof(a) / sizeof(a[0]);
    int x = 3;

    // 1. Su dung ham binary_search co san trong STL
    if (binary_search(a, a + n, x)) {
        cout << "Tim thay " << x << " trong mang." << endl;
    } else {
        cout << "Khong tim thay " << x << endl;
    }

    // 2. Su dung lower_bound: tim vi tri phan tu dau tien >= x
    // Tra ve iterator (con tro) den vi tri do
    auto it_low = lower_bound(a, a + n, x);
    if (it_low != (a + n)) {
        cout << "Lower bound cua " << x << " tai chi so: " << (it_low - a) << endl;
    }

    // 3. Su dung upper_bound: tim vi tri phan tu dau tien > x
    auto it_up = upper_bound(a, a + n, x);
    cout << "Upper bound cua " << x << " tai chi so: " << (it_up - a) << endl;

    return 0;
}
