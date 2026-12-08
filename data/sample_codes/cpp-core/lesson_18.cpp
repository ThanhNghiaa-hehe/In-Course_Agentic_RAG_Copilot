#include <iostream>
#include <string>

// Hàm phụ trợ để in từng ký tự của xâu string theo chỉ số và duyệt for-each
void inChiTietXau(const std::string& s) {
    std::cout << "Do dai xau la: " << s.length() << std::endl;
    std::cout << "Cac ky tu trong xau la: ";
    for (size_t i = 0; i < s.length(); ++i) {
        std::cout << s[i] << " ";
    }
    std::cout << std::endl;
}

int main() {
    // Khởi tạo xâu string ban đầu
    std::string s = "Python";
    inChiTietXau(s);

    // So sánh hai xâu theo thứ tự từ điển
    std::string a = "abc";
    std::string b = "b";
    if (a < b) {
        std::cout << "Xau a co thu tu tu dien nho hon b" << std::endl;
    } else {
        std::cout << "Xau a lon hon hoac bang b" << std::endl;
    }

    return 0;
}
