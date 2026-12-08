#include <iostream>
#include <algorithm>

using namespace std;

// Hàm tính tổng đường đi nhỏ nhất trong mảng 2 chiều dùng quy hoạch động
int tinhTongDuongDiNhoNhat(int a[100][100], int m, int n) {
    int dp[100][100] = {0};
    
    // Khởi tạo điểm xuất phát
    dp[0][0] = a[0][0];
    
    // Khởi tạo hàng đầu tiên
    for (int j = 1; j < n; j++) {
        dp[0][j] = dp[0][j - 1] + a[0][j];
    }
    
    // Khởi tạo cột đầu tiên
    for (int i = 1; i < m; i++) {
        dp[i][0] = dp[i - 1][0] + a[i][0];
    }
    
    // Quy hoạch động cho các ô còn lại
    for (int i = 1; i < m; i++) {
        for (int j = 1; j < n; j++) {
            // Chọn đường đi có tổng nhỏ hơn từ ô bên trên hoặc bên trái
            dp[i][j] = min(dp[i - 1][j], dp[i][j - 1]) + a[i][j];
        }
    }
    
    return dp[m - 1][n - 1];
}

int main() {
    int m = 3, n = 3;
    int a[100][100] = {
        {1, 3, 1},
        {1, 5, 1},
        {4, 2, 1}
    };
    
    // Gọi hàm giải bài toán mảng 2 chiều
    int ketQua = tinhTongDuongDiNhoNhat(a, m, n);
    cout << "Tong duong di nho nhat la: " << ketQua << endl;
    
    return 0;
}
