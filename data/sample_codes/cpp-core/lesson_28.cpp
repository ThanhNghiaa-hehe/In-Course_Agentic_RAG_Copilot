#include <iostream>
#include <vector>

// Ham tron hai day con da duoc sap xep
void merge(std::vector<int>& a, int left, int mid, int right) {
    // Copy noi dung tu doan left den mid vao vector x
    // Copy noi dung tu doan mid + 1 den right vao vector y
    std::vector<int> x(a.begin() + left, a.begin() + mid + 1);
    std::vector<int> y(a.begin() + mid + 1, a.begin() + right + 1);

    int i = 0, j = 0;
    while (i < x.size() && j < y.size()) {
        if (x[i] <= y[j]) {
            a[left++] = x[i++];
        } else {
            a[left++] = y[j++];
        }
    }
    // Day cac phan tu con lai vao mang
    while (i < x.size()) a[left++] = x[i++];
    while (j < y.size()) a[left++] = y[j++];
}

// Thuat toan sap xep tron (Merge Sort) su dung de quy
void mergeSort(std::vector<int>& a, int left, int right) {
    // Dieu kien dung khi day con chi co 1 phan tu
    if (left >= right) return;

    int mid = (left + right) / 2;
    // Goi de quy chia doi day ben trai
    mergeSort(a, left, mid);
    // Goi de quy chia doi day ben phai
    mergeSort(a, mid + 1, right);
    // Tron hai day da sap xep
    merge(a, left, mid, right);
}

int main() {
    std::vector<int> a = {6, 5, 12, 10, 9, 1};
    int n = a.size();

    mergeSort(a, 0, n - 1);

    // In ket qua sau khi sap xep tron
    for (int x : a) {
        std::cout << x << " ";
    }
    return 0;
}
