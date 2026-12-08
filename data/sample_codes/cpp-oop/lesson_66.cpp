#include <iostream>
#include <vector>
#include <string>

// Khai báo lớp Book phục vụ bài toán lập trình hướng đối tượng cuối kỳ
class Book {
private:
    std::string name;
    int quantity;

public:
    // Hàm khởi tạo đối tượng sách
    Book(std::string bookName, int bookQuantity) {
        name = bookName;
        quantity = bookQuantity;
    }

    // Hàm hiển thị thông tin sách
    void display() const {
        std::cout << "Ten sach: " << name << ", So luong: " << quantity << std::endl;
    }
};

int main() {
    // Khởi tạo danh sách các đối tượng sách
    std::vector<Book> library;
    library.push_back(Book("Lap trinh C++", 10));
    library.push_back(Book("Cau truc du lieu", 5));

    // Duyệt và hiển thị thông tin từng cuốn sách trong vector
    for (const auto& book : library) {
        book.display();
    }

    return 0;
}
