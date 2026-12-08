#include <iostream>
#include <queue>
#include <string>

/**
 * Ham sinh cac so nhi phan tu 1 den n su dung cau truc du lieu Hang doi (Queue).
 * Nguyen ly: FIFO (First In First Out) - vao truoc ra truoc.
 */
void generateBinaryNumbers(int n) {
    std::queue<std::string> q;

    // Bat dau bang so nhi phan dau tien la "1" [454s]
    q.push("1");

    for (int i = 0; i < n; ++i) {
        // Lay phan tu o dau hang doi (front) [898s]
        std::string current = q.front();
        q.pop();

        // In ra so nhi phan hien tai
        std::cout << current << " ";

        // Tu so hien tai, sinh ra 2 so tiep theo bang cach them '0' va '1' [1334s]
        // Cac so moi duoc day vao cuoi hang doi (push)
        q.push(current + "0");
        q.push(current + "1");
    }
    std::cout << std::endl;
}

int main() {
    int n;
    std::cout << "Nhap so luong so nhi phan can sinh: ";
    n = 10; // Gia su sinh 10 so dau tien

    // Goi ham thuc hien logic hang doi [1334s]
    generateBinaryNumbers(n);

    return 0;
}
