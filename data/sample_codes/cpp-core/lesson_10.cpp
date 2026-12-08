#include <iostream>

// Hàm tính toán giả lập độ phức tạp O(1)
int getFirstElement(int arr[], int n) {
    if (n > 0) {
        return arr[0]; // Truy cập phần tử qua chỉ số là O(1)
    }
    return 0;
}

int main() {
    int n = 5;
    int arr[5] = {1, 2, 3, 4, 5};

    // Độ phức tạp O(n) khi duyệt mảng một chiều
    std::cout << "Cac phan tu trong mang la: ";
    for (int i = 0; i < n; ++i) {
        std::cout << arr[i] << " ";
    }
    std::cout << std::endl;

    int first = getFirstElement(arr, n);
    std::cout << "Phan tu dau tien la: " << first << std::endl;

    return 0;
}
