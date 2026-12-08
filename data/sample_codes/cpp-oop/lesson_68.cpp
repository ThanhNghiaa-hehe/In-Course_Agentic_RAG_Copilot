#include <iostream>
#include <vector>

// Hàm thực hiện tìm kiếm nhị phân đệ quy trên mảng
int binarySearchRecursive(const std::vector<int>& a, int left, int right, int x) {
    // Điều kiện dừng: khoảng tìm kiếm không hợp lệ
    if (left > right) {
        return -1;
    }
    int mid = left + (right - left) / 2;
    // Nếu tìm thấy phần tử
    if (a[mid] == x) {
        return mid;
    }
    // Nếu phần tử nhỏ hơn ở giữa, tìm bên trái
    if (a[mid] > x) {
        return binarySearchRecursive(a, left, mid - 1, x);
    }
    // Ngược lại, tìm bên phải
    return binarySearchRecursive(a, mid + 1, right, x);
}

int main() {
    // Khởi tạo mảng đã sắp xếp tăng dần
    std::vector<int> a = {1, 3, 5, 7, 9, 11, 13, 15};
    int x = 7;
    int result = binarySearchRecursive(a, 0, a.size() - 1, x);
    
    if (result != -1) {
        std::cout << "Tim thay tai chi so: " << result << std::endl;
    } else {
        std::cout << "Khong tim thay" << std::endl;
    }
    return 0;
}
