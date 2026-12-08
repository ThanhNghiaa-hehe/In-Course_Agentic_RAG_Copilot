#include <iostream>
#include <vector>
#include <algorithm>

using namespace std;

// Hàm tính tổng lớn nhất của một dãy con liên tiếp có độ dài k bằng kỹ thuật cửa sổ trượt
long long findMaxSum(const vector<int>& a, int k) {
    int n = a.size();
    if (n < k) return 0;

    long long current_sum = 0;
    // Tính tổng của cửa sổ đầu tiên từ chỉ số 0 đến k-1
    for (int i = 0; i < k; ++i) {
        current_sum += a[i];
    }

    long long max_val = current_sum;

    // Bắt đầu trượt cửa sổ từ vị trí k đến cuối mảng
    for (int i = k; i < n; ++i) {
        // Cập nhật tổng: cộng phần tử mới vào bên phải, trừ phần tử cũ ở bên trái
        current_sum = current_sum - a[i - k] + a[i];
        max_val = max(max_val, current_sum);
    }

    return max_val;
}

int main() {
    int n, k;
    // Nhập số lượng phần tử n và kích thước cửa sổ k
    if (!(cin >> n >> k)) return 0;

    vector<int> a(n);
    for (int i = 0; i < n; ++i) {
        cin >> a[i];
    }

    // Thực hiện kỹ thuật cửa sổ trượt và in kết quả
    cout << findMaxSum(a, k) << endl;

    return 0;
}
