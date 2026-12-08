#include <iostream>
#include <queue>
#include <vector>

using namespace std;

// Hàm phụ trợ tính chi phí nối dây nhỏ nhất dùng priority_queue
long long tinhChiPhiNoiDay(vector<int>& doDaiDay) {
    // Khởi tạo hàng đợi ưu tiên min-heap
    priority_queue<int, vector<int>, greater<int>> pq;
    for (int x : doDaiDay) {
        pq.push(x);
    }
    
    long long tongChiPhi = 0;
    while (pq.size() > 1) {
        int day1 = pq.top(); pq.pop();
        int day2 = pq.top(); pq.pop();
        
        int dayMoi = day1 + day2;
        tongChiPhi += dayMoi;
        pq.push(dayMoi);
    }
    return tongChiPhi;
}

int main() {
    // Khai báo priority_queue mặc định là max-heap
    priority_queue<int> pqMax;
    pqMax.push(10);
    pqMax.push(20);
    pqMax.push(5);
    
    cout << "Phan tu lon nhat trong hang doi uu tien: " << pqMax.top() << endl;
    
    vector<int> mangDay = {4, 3, 2, 6};
    cout << "Tong chi phi noi day la: " << tinhChiPhiNoiDay(mangDay) << endl;
    
    return 0;
}
