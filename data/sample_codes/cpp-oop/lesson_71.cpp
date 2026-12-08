#include <iostream>
#include <string>
#include <cctype>

// Hàm phụ trợ chuẩn hóa và xử lý xâu ký tự nâng cao
void xu_ly_xau(std::string &s) {
    for (size_t i = 0; i < s.length(); ++i) {
        // Chuyển ký tự hoa sang thường sử dụng kỹ năng xử lý xâu
        s[i] = tolower(s[i]);
    }
}

int main() {
    // Khai báo xâu S theo kỹ năng xử lý xâu nâng cao
    std::string s = "Lap Trinh C++ OOP";
    
    // Gọi hàm xử lý
    xu_ly_xau(s);
    
    // In kết quả xâu sau khi xử lý
    std::cout << "Xau sau khi chuan hoa: " << s << std::endl;
    return 0;
}
