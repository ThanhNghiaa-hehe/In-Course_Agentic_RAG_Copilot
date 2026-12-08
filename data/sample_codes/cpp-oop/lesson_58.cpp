#include <iostream>
#include <string>

// Cấu trúc một Node trong danh sách liên kết đơn
struct Node {
    int data;
    Node* next;
};

// Hàm tạo một node mới (cấp phát động)
Node* makeNode(int x) {
    Node* newNode = new Node();
    newNode->data = x;
    newNode->next = nullptr;
    return newNode;
}

// Hàm thêm một phần tử vào đầu danh sách liên kết
void insertFirst(Node* &head, int x) {
    Node* newNode = makeNode(x);
    // Cho phần next của node mới trỏ vào head hiện tại
    newNode->next = head;
    // Cập nhật head là node mới
    head = newNode;
}

// Hàm duyệt danh sách liên kết và in giá trị
void printList(Node* head) {
    Node* temp = head;
    // Duyệt chừng nào temp chưa trỏ đến NULL
    while (temp != nullptr) {
        std::cout << temp->data << " ";
        temp = temp->next;
    }
    std::cout << std::endl;
}

int main() {
    Node* head = nullptr; // Khởi tạo danh sách rỗng

    // Thêm các phần tử vào danh sách
    insertFirst(head, 30);
    insertFirst(head, 20);
    insertFirst(head, 10);

    std::cout << "Danh sach lien ket: ";
    printList(head);

    return 0;
}
