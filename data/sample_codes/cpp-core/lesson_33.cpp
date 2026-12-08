#include <iostream>
#include <vector>
#include <algorithm>
#include <map>

using namespace std;

// Hàm so sánh để sắp xếp theo tần suất xuất hiện (Giây 3981)
// Ưu tiên phần tử xuất hiện nhiều hơn, nếu bằng nhau thì số nhỏ hơn đứng trước
bool compareFrequency(const pair<int, int>& a, const pair<int, int>& b) {
    if (a.second != b.second) {
        return a.second > b.second;
    }
    return a.first < b.first;
}

// Hàm tìm kiếm cặp phần tử có tổng bằng K (Giây 1704)
// Sử dụng Binary Search để tối ưu độ phức tạp O(NlogN) thay vì O(N^2) (Giây 947)
void findPairs(vector<int>& arr, int n, int k) {
    sort(arr.begin(), arr.end());
    long long count = 0;
    for (int i = 0; i < n; i++) {
        int target = k - arr[i];
        // Tìm kiếm phần tử còn lại trong đoạn đã sắp xếp
        if (binary_search(arr.begin() + i + 1, arr.end(), target)) {
            count++;
        }
    }
    cout << count << endl;
}

int main() {
    int n, k;
    // Nhập số lượng phần tử và giá trị cần tìm (Giây 4730, 6097)
    if (cin >> n >> k) {
        vector<int> a(n);
        for (int i = 0; i < n; i++) {
            cin >> a[i];
        }
        
        // Thực hiện giải thuật tìm kiếm cặp số
        findPairs(a, n, k);
    }
    return 0;
}
