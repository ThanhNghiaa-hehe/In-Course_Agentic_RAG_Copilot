#include <iostream>

// Hàm minh họa cách truyền tham số là con trỏ để thay đổi giá trị biến gốc
// Xuất hiện tại mốc [1607s] trong bài giảng
void thayDoiGiaTri(int* ptr) {
    if (ptr != nullptr) {
        *ptr = 1000; // Giải tham chiếu để cập nhật giá trị tại địa chỉ ô nhớ
    }
}

int main() {
    // Khai báo biến và con trỏ trỏ đến biến đó [383s]
    int k = 500;
    int* p = &k; 

    std::cout << "Gia tri k truoc khi doi: " << k << std::endl;
    thayDoiGiaTri(&k);
    std::cout << "Gia tri k sau khi dung con tro: " << k << std::endl;

    // Mối quan hệ giữa mảng và con trỏ [2063s]
    int a[] = {57, 28, 32, 9, 5};
    int* ptr_a = a; // Tên mảng a thực chất là con trỏ trỏ đến phần tử đầu tiên

    std::cout << "Duyet mang dung con tro (a + i):" << std::endl;
    for (int i = 0; i < 5; ++i) {
        // *(a + i) tương đương với a[i] [2063s]
        std::cout << "Phan tu tai index " << i << " la: " << *(ptr_a + i) << std::endl;
    }

    // Minh họa toán tử tăng con trỏ [3797s]
    int* p_move = a;
    std::cout << "Gia tri hien tai: " << *p_move << std::endl;
    p_move++; // Dịch chuyển con trỏ sang phần tử kế tiếp
    std::cout << "Gia tri sau khi p++: " << *p_move << std::endl;

    return 0;
}
