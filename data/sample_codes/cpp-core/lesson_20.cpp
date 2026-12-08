#include <iostream>
#include <vector>

// Hàm minh họa cách sử dụng Iterator để duyệt vector
void duyetBangIterator(std::vector<int>& v) {
    // it++ dịch chuyển iterator từng bước qua các phần tử
    for (std::vector<int>::iterator it = v.begin(); it != v.end(); ++it) {
        std::cout << *it << " "; // Giải tham chiếu iterator để lấy giá trị
    }
}

int main() {
    // Khai báo vector (mảng động) và thêm phần tử bằng push_back
    std::vector<int> v;
    v.push_back(10);
    v.push_back(20);
    v.push_back(30);

    // Lấy số lượng phần tử hiện có bằng hàm size()
    std::cout << "Kich thuoc vector: " << v.size() << std::endl;

    // Duyệt vector bằng range-based for loop
    for (int x : v) {
        std::cout << x << " ";
    }

    std::cout << "\nDuyet bang iterator: ";
    duyetBangIterator(v);

    return 0;
}
