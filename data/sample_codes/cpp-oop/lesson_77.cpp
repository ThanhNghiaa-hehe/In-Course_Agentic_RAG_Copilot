#include <iostream>
#include <set>
#include <map>
#include <vector>

using namespace std;

/**
 * Ham su dung map de dem so lan xuat hien cua cac phan tu.
 * Map tu dong sap xep cac key theo thu tu tang dan.
 */
void demSoLanXuatHien(const vector<int>& arr) {
    map<int, int> counts;
    for (int x : arr) {
        counts[x]++;
    }
    
    // Duyet qua map bang iterator (chi dung ++ hoac --)
    for (auto it = counts.begin(); it != counts.end(); ++it) {
        cout << it->first << " : " << it->second << endl;
    }
}

int main() {
    // Set: Luu tru cac gia tri duy nhat va tu dong sap xep
    set<int> unique_elements;
    unique_elements.insert(10);
    unique_elements.insert(20);
    unique_elements.insert(10); // Gia tri trung lap se bi loai bo

    // Multiset: Cho phep luu tru cac gia tri trung nhau
    multiset<int> multi_elements;
    multi_elements.insert(5);
    multi_elements.insert(5);
    multi_elements.insert(15);

    vector<int> data = {1, 2, 2, 3, 1, 4, 4, 4};
    demSoLanXuatHien(data);

    return 0;
}
