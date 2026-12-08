#include <iostream>
#include <set>

// Hàm phụ trợ hiển thị các phần tử trong set
void printSet(const std::set<int>& s) {
    // Sử dụng vòng lặp for-each để duyệt qua set
    for (int x : s) {
        std::cout << x << " ";
    }
    std::cout << "\n";
}

int main() {
    // Khởi tạo set để lưu trữ tập hợp các số duy nhất theo thứ tự tăng dần
    std::set<int> mySet;

    // Thêm các phần tử vào set bằng hàm insert
    mySet.insert(300);
    mySet.insert(100);
    mySet.insert(200);
    mySet.insert(100); // Phần tử trùng lặp sẽ bị bỏ qua

    std::cout << "Cac phan tu trong set (da sap xep va duy nhat): ";
    printSet(mySet);

    // Sử dụng hàm find để tìm kiếm phần tử
    auto it = mySet.find(200);
    if (it != mySet.end()) {
        std::cout << "Tim thay phan tu: " << *it << "\n";
    }

    // In ra số lượng phần tử hiện tại trong set
    std::cout << "So luong phan tu: " << mySet.size() << "\n";

    return 0;
}
