#include <iostream>

// Su dung define de dinh nghia hang so (khong co dau cham phay o cuoi)
#define PI 3.14
#define INF 1000000007

// Su dung typedef de tao ten thay the cho kieu du lieu (phai co dau cham phay)
typedef long long ll;

// Ham su dung kieu du lieu ll vua dinh nghia
void inSoLon(ll n) {
    std::cout << "So lon la: " << n << std::endl;
}

int main() {
    // Su dung hang so tu define
    std::cout << "Gia tri PI: " << PI << std::endl;
    
    // Su dung kieu du lieu ll tu typedef
    ll x = 1000000000000LL;
    inSoLon(x);
    
    std::cout << "Gia tri INF: " << INF << std::endl;

    return 0;
}
