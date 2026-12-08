#include <iostream>
#include <string>
#include <cctype>

// Hàm viết hoa chữ cái đầu của xâu kí tự
void vietHoa(std::string &s) {
    if (!s.empty()) {
        s[0] = toupper(s[0]);
    }
}

int main() {
    // Khai báo xâu kí tự string trong C++
    std::string s;
    std::cout << "Nhap vao mot xau: ";
    if (std::getline(std::cin, s)) {
        vietHoa(s);
        std::cout << "Xau sau khi xu ly: " << s << std::endl;
    }
    return 0;
}
