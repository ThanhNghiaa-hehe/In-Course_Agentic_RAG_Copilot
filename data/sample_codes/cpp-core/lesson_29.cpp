#include <iostream>
#include <algorithm>

using namespace std;

// Hàm vun đống (heapify) để duy trì tính chất Max Heap
// n là kích thước mảng, i là chỉ số nút cần vun đống
void heapify(int arr[], int n, int i) {
    int largest = i; // Giả định nút gốc là lớn nhất
    int left = 2 * i + 1; // Chỉ số con bên trái (2i + 1)
    int right = 2 * i + 2; // Chỉ số con bên phải (2i + 2)

    // Kiểm tra nếu con bên trái lớn hơn gốc
    if (left < n && arr[left] > arr[largest])
        largest = left;

    // Kiểm tra nếu con bên phải lớn hơn giá trị lớn nhất hiện tại
    if (right < n && arr[right] > arr[largest])
        largest = right;

    // Nếu giá trị lớn nhất không phải là gốc
    if (largest != i) {
        swap(arr[i], arr[largest]);

        // Đệ quy vun đống cho cây con bị ảnh hưởng
        heapify(arr, n, largest);
    }
}

// Hàm thực hiện thuật toán Heap Sort
void heapSort(int arr[], int n) {
    // Bước 1: Xây dựng Max Heap (vun đống từ dưới lên)
    // Bắt đầu từ nút không phải lá cuối cùng (n/2 - 1)
    for (int i = n / 2 - 1; i >= 0; i--) {
        heapify(arr, n, i);
    }

    // Bước 2: Trích xuất phần tử từ heap
    for (int i = n - 1; i > 0; i--) {
        // Đưa phần tử lớn nhất (gốc) về cuối mảng
        swap(arr[0], arr[i]);

        // Gọi heapify trên heap đã giảm kích thước để tìm gốc mới
        heapify(arr, i, 0);
    }
}

int main() {
    int arr[] = {12, 11, 13, 5, 6, 7};
    int n = sizeof(arr) / sizeof(arr[0]);

    // Gọi thuật toán sắp xếp vun đống
    heapSort(arr, n);

    // In kết quả mảng đã sắp xếp
    for (int i = 0; i < n; ++i) {
        cout << arr[i] << " ";
    }
    return 0;
}
