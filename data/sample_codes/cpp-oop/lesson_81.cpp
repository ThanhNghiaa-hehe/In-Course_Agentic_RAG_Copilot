#include <iostream>

// Cấu trúc của một node trong danh sách liên kết đơn
struct Node {
    int data;
    Node* next;
};

// Hàm tạo một node mới với dữ liệu x
Node* makeNode(int x) {
    // Cấp phát động cho một node mới
    Node* newNode = new Node();
    newNode->data = x;
    newNode->next = nullptr;
    return newNode;
}

// Hàm thêm một node vào cuối danh sách liên kết
// Sử dụng tham chiếu đến con trỏ (Node* &head) để thay đổi được head bên ngoài
void pushBack(Node* &head, int x) {
    Node* newNode = makeNode(x);
    if (head == nullptr) {
        head = newNode;
        return;
    }
    Node* temp = head;
    // Duyệt đến node cuối cùng của danh sách
    while (temp->next != nullptr) {
        temp = temp->next;
    }
    // Cho phần next của node cuối trỏ vào node mới
    temp->next = newNode;
}

int main() {
    Node* head = nullptr;

    // Thêm các phần tử vào danh sách liên kết
    pushBack(head, 100);
    pushBack(head, 200);
    pushBack(head, 300);

    // Duyệt và in danh sách liên kết bằng toán tử mũi tên ->
    Node* temp = head;
    while (temp != nullptr) {
        std::cout << temp->data << " -> ";
        temp = temp->next;
    }
    std::cout << "NULL" << std::endl;

    return 0;
}
