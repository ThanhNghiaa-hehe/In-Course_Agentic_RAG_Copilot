#include <iostream>
#include <vector>

using namespace std;

// Khai báo các mảng đánh dấu cột và đường chéo
int n, x[100];
bool col[100], d1[100], d2[100];

// Hàm in kết quả cấu hình quân hậu đã tìm được
void printResult() {
    for (int i = 1; i <= n; i++) {
        // In ra con hậu ở hàng thứ i nằm ở cột x[i]
        cout << "Con hau o hang thu " << i << " nam o cot " << x[i] << endl;
    }
    cout << "-----------------" << endl;
}

// Hàm quay lui (backtracking) để xếp quân hậu vào hàng thứ i
void solve(int i) {
    for (int j = 1; j <= n; j++) {
        // Kiểm tra xem cột j, đường chéo xuôi (i-j+n) và đường chéo ngược (i+j-1) có trống không
        if (col[j] && d1[i - j + n] && d2[i + j - 1]) {
            x[i] = j; // Gán quân hậu hàng i vào cột j
            
            // Đánh dấu cột và các đường chéo đã bị chiếm giữ
            col[j] = d1[i - j + n] = d2[i + j - 1] = false;

            if (i == n) {
                printResult(); // Nếu đã xếp đến hàng cuối cùng thì in kết quả
            } else {
                solve(i + 1); // Gọi đệ quy thử cho hàng tiếp theo
            }

            // Bước quay lui: Trả lại trạng thái ban đầu để thử các khả năng khác
            col[j] = d1[i - j + n] = d2[i + j - 1] = true;
        }
    }
}

int main() {
    // Nhập kích thước bàn cờ n x n
    n = 4;

    // Khởi tạo ban đầu: tất cả các cột và đường chéo đều trống (true)
    for (int i = 1; i < 100; i++) {
        col[i] = d1[i] = d2[i] = true;
    }

    // Bắt đầu thuật toán quay lui từ hàng thứ 1
    solve(1);

    return 0;
}
