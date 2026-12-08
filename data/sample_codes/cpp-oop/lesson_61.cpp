#include <iostream>
#include <string>
#include <vector>
#include <sstream>
#include <algorithm>

using namespace std;

// Ham chuyen doi xau sang in thuong theo huong dan tai [1652s]
string toLower(string s) {
    for (int i = 0; i < s.size(); i++) {
        s[i] = tolower(s[i]);
    }
    return s;
}

// Ham chuan hoa ten sinh vien va tach tu theo yeu cau tai [2182s]
string normalizeName(string name) {
    stringstream ss(name);
    string word, res = "";
    while (ss >> word) {
        word = toLower(word);
        word[0] = toupper(word[0]);
        res += word + " ";
    }
    if (!res.empty()) res.pop_back(); // Xoa dau cach thua cuoi cung
    return res;
}

int main() {
    // Mo phong logic xu ly email va ma sinh vien tai [1914s]
    string hoTen = "nguyen VAN aN";
    string ngaySinh = "05/01/2002";

    string chuanHoa = normalizeName(hoTen);
    cout << "Ten chuan hoa: " << chuanHoa << endl;

    // Tach ten de tao email
    stringstream ss(chuanHoa);
    vector<string> v;
    string word;
    while (ss >> word) v.push_back(toLower(word));

    string email = v.back(); // Lay ten
    for (int i = 0; i < v.size() - 1; i++) {
        email += v[i][0]; // Lay cac chu cai dau cua ho dem
    }
    email += "@ptit.edu.vn";

    cout << "Email sinh vien: " << email << endl;
    
    return 0;
}
