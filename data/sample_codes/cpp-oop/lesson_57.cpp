#include <iostream>

// Ham minh hoa viec truyen con tro de thay doi gia tri goc (Transcript [1055s])
void gapDoiGiaTri(int* ptr) {
    if (ptr != nullptr) {
        // Toan tu * de truy cap vao gia tri tai o nho
        *ptr = (*ptr) * 2;
    }
}

int main() {
    // Khai bao bien va con tro (Transcript [496s])
    int a = 10;
    int* ptr = &a; // Toan tu & lay dia chi cua bien a

    // Khai bao con tro null (Transcript [269s])
    int* ptrNull = nullptr;

    // Thay doi gia tri thong qua con tro (Transcript [781s])
    *ptr = 20;

    // Minh hoa moi quan he giua mang va con tro (Transcript [1528s], [1779s])
    int arr[] = {1, 2, 3, 4, 5};
    int* pArr = arr; // Ten mang la dia chi phan tu dau tien

    std::cout << "Gia tri a: " << a << std::endl;
    
    // Goi ham truyen dia chi (Transcript [1055s])
    gapDoiGiaTri(&a);
    
    // Duyet mang bang con tro (Transcript [1528s])
    for (int i = 0; i < 5; ++i) {
        // *(pArr + i) tuong duong voi arr[i]
        std::cout << *(pArr + i) << " ";
    }

    return 0;
}
