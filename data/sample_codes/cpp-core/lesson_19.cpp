#include <iostream>
#include <vector>

using namespace std;

// Biến toàn cục để lưu kích thước ma trận
int n, m;
int a[100][100];

// Hàm loang (Flood Fill) để đánh dấu các ô thuộc cùng một đảo
// Sử dụng đệ quy để duyệt 4 hướng xung quanh ô hiện tại
void loang(int i, int j) {
    // Đánh dấu ô hiện tại đã thăm bằng cách chuyển giá trị về 0
    a[i][j] = 0;

    // Mảng hướng: trên, dưới, trái, phải
    int dx[] = {-1, 1, 0, 0};
    int dy[] = {0, 0, -1, 1};

    for (int k = 0; k < 4; k++) {
        int i1 = i + dx[k];
        int j1 = j + dy[k];

        // Kiểm tra điều kiện biên và ô đó có phải là phần tử của đảo (giá trị 1) không
        if (i1 >= 0 && i1 < n && j1 >= 0 && j1 < m && a[i1][j1] == 1) {
            loang(i1, j1);
        }
    }
}

int main() {
    // Nhập kích thước ma trận n hàng, m cột
    if (!(cin >> n >> m)) return 0;

    // Nhập các phần tử của ma trận
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < m; j++) {
            cin >> a[i][j];
        }
    }

    int so_luong_dao = 0;
    // Duyệt qua từng ô của ma trận
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < m; j++) {
            // Nếu gặp ô có giá trị 1, đó là bắt đầu của một đảo mới
            if (a[i][j] == 1) {
                so_luong_dao++;
                loang(i, j); // Gọi hàm loang để đánh dấu toàn bộ đảo này
            }
        }
    }

    cout << "So luong dao dem duoc la: " << so_luong_dao << endl;

    return 0;
}
