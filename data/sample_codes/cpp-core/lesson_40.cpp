#include <iostream>
#include <string>
#include <vector>
#include <algorithm>

using namespace std;

// Ham tinh so du cua mot so nguyen lon (dang xau) cho mot so long long
// Dung de giai quyet bai toan modulo khi so n co do dai len den 1000 chu so
long long calculateRemainder(string n, long long m) {
    long long res = 0;
    for (char c : n) {
        // Cong thuc: (a * 10 + b) % m = ((a % m) * 10 + b) % m
        res = (res * 10 + (c - '0')) % m;
    }
    return res;
}

// Ham so sanh tuy chinh de sap xep cac xau ky tu
// Muc tieu: ghep cac xau lai de tao thanh so co gia tri lon nhat
bool compareStrings(string a, string b) {
    // So sanh hai cach ket hop: a+b va b+a
    return a + b > b + a;
}

int main() {
    // Minh hoa bai toan chia du so nguyen lon
    string bigNum = "123456789123456789123456789";
    long long m = 1000000007;
    cout << "So du cua so lon: " << calculateRemainder(bigNum, m) << endl;

    // Minh hoa bai toan sap xep xau de tao so lon nhat
    vector<string> arr = {"54", "546", "548", "60"};
    sort(arr.begin(), arr.end(), compareStrings);

    cout << "Ket qua ghep xau lon nhat: ";
    for (const string &s : arr) {
        cout << s;
    }
    cout << endl;

    return 0;
}
