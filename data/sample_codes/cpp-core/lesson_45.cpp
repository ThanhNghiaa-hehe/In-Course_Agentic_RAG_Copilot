#include <iostream>
#include <deque>
#include <vector>

// Ham giai bai toan tim phan tu lon nhat trong moi cua so truot co k
// Su dung deque de duy tri cac chi so phan tu theo thu tu giam dan
void slidingWindowMax(const std::vector<int>& a, int k) {
    std::deque<int> dq; // Luu tru chi so (index) cua cac phan tu

    for (int i = 0; i < a.size(); ++i) {
        // Loai bo chi so phan tu da nam ngoai cua so truot hien tai
        if (!dq.empty() && dq.front() <= i - k) {
            dq.pop_front();
        }

        // Duy tri deque giam dan: loai bo cac phan tu nho hon phan tu hien tai
        while (!dq.empty() && a[dq.back()] <= a[i]) {
            dq.pop_back();
        }

        // Them chi so hien tai vao cuoi deque
        dq.push_back(i);

        // In ra phan tu lon nhat cua cua so (luon nam o dau deque)
        if (i >= k - 1) {
            std::cout << a[dq.front()] << " ";
        }
    }
    std::cout << std::endl;
}

int main() {
    // Minh hoa cac thao tac co ban cua deque (hang doi hai dau)
    std::deque<int> q;
    
    // Them phan tu vao ca hai dau
    q.push_back(10);  // [10]
    q.push_front(20); // [20, 10]
    q.push_back(5);   // [20, 10, 5]

    if (!q.empty()) {
        std::cout << "Dau hang doi: " << q.front() << std::endl;
        std::cout << "Cuoi hang doi: " << q.back() << std::endl;
    }

    // Ung dung: Tim max trong cua so truot
    std::vector<int> arr = {7, 3, 1, 2, 8, 6, 4, 1, 0};
    int k = 3;
    std::cout << "Ket qua Sliding Window Max (k=3): ";
    slidingWindowMax(arr, k);

    return 0;
}
