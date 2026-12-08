#include <algorithm>
#include <iostream>
#include <string>
#include <vector>

using namespace std;

// Tìm ước nguyên tố nhỏ nhất của n bằng vòng lặp while (Transcript [389s])
int uocNguyenToNhoNhat(int n) {
    for (int d = 2; d * d <= n; ++d) {
        if (n % d == 0) {
            return d;
        }
    }
    return n;
}

// Comparator sắp xếp danh sách thí sinh theo GPA giảm dần, cùng GPA thì mã tăng dần (Transcript [2018s], [2396s])
struct ThiSinh {
    string ma;
    string ten;
    double gpa;
};

bool compareThiSinh(const ThiSinh& a, const ThiSinh& b) {
    if (a.gpa != b.gpa) {
        return a.gpa > b.gpa;
    }
    return a.ma < b.ma;
}

int main() {
    int n = 36;
    while (n != 1) {
        int d = uocNguyenToNhoNhat(n);
        cout << d << " ";
        n /= d;
    }
    cout << endl;

    vector<ThiSinh> ds = {
        {"TS01", "Nguyen Van A", 3.45},
        {"TS02", "Le Thi B", 3.80},
    };
    sort(ds.begin(), ds.end(), compareThiSinh);
    for (const auto& ts : ds) {
        cout << ts.ma << " " << ts.ten << " " << ts.gpa << endl;
    }
    return 0;
}
