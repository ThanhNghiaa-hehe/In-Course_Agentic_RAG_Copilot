#include <iostream>
#include <stack>

// Hàm kiểm tra và minh họa ngăn xếp (stack) với cơ chế LIFO
void demoStackOperations() {
    std::stack<int> myStack;
    
    // Thêm phần tử vào stack (push)
    myStack.push(10);
    myStack.push(20);
    myStack.push(30);

    // Kiểm tra phần tử trên cùng (top) và lấy ra (pop)
    std::cout << "Phan tu tren cung: " << myStack.top() << std::endl;
    myStack.pop();
    std::cout << "Sau khi pop, phan tu tren cung moi: " << myStack.top() << std::endl;

    // Kiểm tra stack có rỗng không (empty)
    if (myStack.empty()) {
        std::cout << "Stack rong" << std::endl;
    } else {
        std::cout << "Stack khong rong" << std::endl;
    }
}

int main() {
    // Gọi hàm demo cấu trúc dữ liệu Ngăn xếp (Stack)
    demoStackOperations();
    return 0;
}
