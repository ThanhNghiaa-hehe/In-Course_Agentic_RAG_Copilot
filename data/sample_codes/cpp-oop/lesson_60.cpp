#include <iostream>
#include <string>
#include <vector>
#include <map>
#include <algorithm>

// Hàm hỗ trợ chuẩn hóa chuỗi và định dạng mã sinh viên hoặc sản phẩm
std::string formatCode(int id) {
    std::string temp = std::to_string(id);
    // Đảm bảo mã đủ 4 chữ số bằng cách thêm số 0 vào đầu
    while (temp.size() < 4) {
        temp = "0" + temp;
    }
    return "PTIT-" + temp;
}

int main() {
    std::ios_base::sync_with_stdio(false);
    std::cin.tie(NULL);

    int n;
    if (std::cin >> n) {
        std::vector<std::string> danhSach;
        for (int i = 1; i <= n; ++i) {
            std::string code = formatCode(i);
            danhSach.push_back(code);
        }

        // In ra danh sách các mã đã chuẩn hóa từ đề thi PTIT
        for (const auto& s : danhSach) {
            std::cout << s << "\n";
        }
    }

    return 0;
}
