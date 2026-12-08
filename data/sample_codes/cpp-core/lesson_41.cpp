#include <iostream>
#include <vector>
#include <algorithm>

// Ham in cau hinh mang
void inCauHinh(const std::vector<int>& a) {
    for (int x : a) {
        std::cout << x << " ";
    }
    std::cout << "\n";
}

int main() {
    // Khoi tao cau hinh hoang vi dau tien
    std::vector<int> a = {1, 2, 3};
    
    std::cout << "Cau hinh dau tien: ";
    inCauHinh(a);
    
    // Su dung thuat toan sinh ke tiep voi std::next_permutation
    bool conThanhVien = std::next_permutation(a.begin(), a.end());
    
    if (conThanhVien) {
        std::cout << "Cau hinh ke tiep: ";
        inCauHinh(a);
    }
    
    return 0;
}
