#include <iostream>
#include <vector>

// Bien toan cuc de luu tru trang thai bai toan
int n;
int x[20];
bool used[20];

// Ham in ra mot cau hinh hoan vi tim duoc
void print_result() {
    for (int i = 1; i <= n; ++i) {
        std::cout << x[i] << " ";
    }
    std::cout << std::endl;
}

// Thuat toan quay lui (Backtracking) de sinh hoan vi
void backtrack(int i) {
    for (int j = 1; j <= n; ++j) {
        // Kiem tra xem gia tri j da duoc su dung chua
        if (!used[j]) {
            x[i] = j;      // Ghi nhan ket qua tai vi tri i
            used[j] = true; // Danh dau gia tri j da bi chiem cho

            if (i == n) {
                print_result(); // Neu da du cau hinh thi in ra
            } else {
                backtrack(i + 1); // De quy den vi tri tiep theo
            }

            // Buoc quan trong: Tra lai gia tri (Backtrack)
            // Neu khong tra lai thi chi in duoc mot cau hinh duy nhat
            used[j] = false;
        }
    }
}

int main() {
    // Nhap n de tim hoan vi tu 1 den n
    if (!(std::cin >> n)) n = 3;

    // Khoi tao mang danh dau
    for (int i = 0; i < 20; ++i) used[i] = false;

    // Bat dau thuat toan tu vi tri dau tien
    backtrack(1);

    return 0;
}
