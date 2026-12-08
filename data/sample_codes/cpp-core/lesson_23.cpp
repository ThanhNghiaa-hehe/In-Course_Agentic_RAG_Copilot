#include <iostream>
#include <map>
#include <string>

// Hàm phụ trợ đếm tần suất xuất hiện của các từ trong mảng sử dụng std::map
void demTanSuatTu(const std::string arr[], int n) {
    std::map<std::string, int> mp;
    for (int i = 0; i < n; ++i) {
        mp[arr[i]]++;
    }
    
    // In kết quả tần suất của từng từ
    for (auto pair : mp) {
        std::cout << pair.first << ": " << pair.second << std::endl;
    }
}

int main() {
    // Khởi tạo và sử dụng std::map để lưu cặp key-value ánh xạ
    std::map<int, int> diemSo;
    diemSo.insert({100, 200});
    diemSo[300] = 400;

    // Xóa phần tử theo key
    diemSo.erase(100);

    // Thử nghiệm đếm tần suất với mảng từ
    std::string danhSachTu[] = {"java", "cpp", "java", "map"};
    demTanSuatTu(danhSachTu, 4);

    return 0;
}
