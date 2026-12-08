#include <iostream>
#include <vector>

// Hàm thực hiện thuật toán sắp xếp chọn (Selection Sort)
void selectionSort(std::vector<int>& a) {
    int n = a.size();
    for (int i = 0; i < n - 1; ++i) {
        int min_idx = i;
        for (int j = i + 1; j < n; ++j) {
            if (a[j] < a[min_idx]) {
                min_idx = j;
            }
        }
        // Hoán vị phần tử nhỏ nhất về vị trí i
        int temp = a[min_idx];
        a[min_idx] = a[i];
        a[i] = temp;
    }
}

int main() {
    std::vector<int> a = {64, 25, 12, 22, 11};
    selectionSort(a);
    
    // In mảng sau khi sắp xếp
    for (int x : a) {
        std::cout << x << " ";
    }
    std::cout << std::endl;
    return 0;
}
