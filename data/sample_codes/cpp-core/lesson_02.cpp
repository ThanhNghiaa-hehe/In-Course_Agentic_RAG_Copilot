#include <bits/stdc++.h>
using namespace std;

// Hằng số const và ép kiểu (type casting) trong C++ (Bài 2)
int main()
{
    const double PI = 3.14;
    long long x;
    cin >> x;
    double thuong = (double)x / 2;
    long long sum = x * x * x + 3 * x * x + x + 1;
    cout << PI << " " << thuong << " " << sum;
    return 0;
}
