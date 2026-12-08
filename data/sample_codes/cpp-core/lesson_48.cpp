#include <iostream>
#include <vector>

using namespace std;

/**
 * Hàm đếm số lượng phân đoạn (segment) có tổng nhỏ hơn hoặc bằng S.
 * Sử dụng kỹ thuật hai con trỏ (Two Pointers) để tối ưu độ phức tạp O(n).
 */
long long countSegmentsWithSmallSum(int n, long long s, const vector<int>& a) {
    long long count = 0;
    long long current_sum = 0;
    int left = 0;

    // Duyệt con trỏ right (chỉ số y trong transcript) từ đầu đến cuối mảng
    for (int right = 0; right < n; ++right) {
        current_sum += a[right];

        // Nếu tổng hiện tại vượt quá S, dịch con trỏ left sang phải để giảm tổng
        while (current_sum > s && left <= right) {
            current_sum -= a[left];
            left++;
        }

        // Với mỗi chỉ số right, số lượng segment kết thúc tại right có tổng <= S
        // chính là độ dài của đoạn [left, right]
        count += (right - left + 1);
    }
    return count;
}

int main() {
    int n;
    long long s;

    // Nhập số lượng phần tử n và ngưỡng tổng S (sử dụng long long để tránh tràn số)
    if (!(cin >> n >> s)) return 0;

    vector<int> a(n);
    for (int i = 0; i < n; ++i) {
        cin >> a[i];
    }

    // Tính toán và in ra kết quả số lượng segment thỏa mãn
    long long result = countSegmentsWithSmallSum(n, s, a);
    cout << result << endl;

    return 0;
}
