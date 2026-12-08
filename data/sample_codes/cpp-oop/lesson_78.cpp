#include <iostream>

// Ham kiem tra mot chu so co phai la so nguyen to hay khong
// Su dung cau truc switch-case de re nhanh theo gia tri cu the
bool isPrimeDigit(int n) {
    switch (n) {
        case 2:
        case 3:
        case 5:
        case 7:
            return true;
        default:
            return false;
    }
}

// Ham kiem tra dieu kien bat dang thuc tam giac
// Su dung if-else voi cac toan tu logic de kiem tra nhieu dieu kien
void checkTriangle(int a, int b, int c) {
    // Kiem tra 3 canh duong va tong 2 canh lon hon canh con lai
    if (a > 0 && b > 0 && c > 0 && (a + b > c) && (a + c > b) && (b + c > a)) {
        std::cout << "Yes" << std::endl;
    } else {
        std::cout << "No" << std::endl;
    }
}

int main() {
    int num = 7;
    
    // Kiem tra so nguyen to mot chu so
    if (isPrimeDigit(num)) {
        std::cout << num << " la so nguyen to mot chu so" << std::endl;
    }

    // Kiem tra tam giac voi 3 canh cho truoc
    int x = 3, y = 4, z = 5;
    checkTriangle(x, y, z);

    return 0;
}
