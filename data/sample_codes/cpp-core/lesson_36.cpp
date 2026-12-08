#include <iostream>

using namespace std;

// Hàm tính lũy thừa nhị phân (Binary Exponentiation) 
// Giúp tính (a^b) % m một cách hiệu quả với độ phức tạp O(log b)
long long power(long long a, long long b, long long m) {
    long long res = 1;
    a %= m;
    while (b > 0) {
        if (b % 2 == 1) res = (res * a) % m;
        a = (a * a) % m;
        b /= 2;
    }
    return res;
}

// Hàm tính nghịch đảo modulo dựa trên định lý Fermat nhỏ
// Điều kiện: m là số nguyên tố và a không chia hết cho m
long long modularInverse(long long n, long long m) {
    // Theo định lý Euler/Fermat: n^(phi(m)-1) % m
    // Nếu m nguyên tố, phi(m) = m - 1, nên nghịch đảo là n^(m-2) % m
    return power(n, m - 2, m);
}

int main() {
    long long a = 5, b = 13, m = 1000000007;

    // Tính lũy thừa tận cùng hoặc modulo lớn
    cout << "Ket qua luy thua: " << power(a, b, m) << endl;

    // Tính nghịch đảo modulo để phục vụ tính tổ hợp chập k của n (nCr)
    cout << "Nghich dao modulo cua " << a << " la: " << modularInverse(a, m) << endl;

    return 0;
}
