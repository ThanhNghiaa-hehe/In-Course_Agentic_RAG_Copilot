#include <iostream>
#include <string>
#include <map>
#include <cctype>

using namespace std;

// Hàm kiểm tra hai xâu có phải là biến thể của nhau (Anagram) hay không
// Sử dụng map để đếm tần suất xuất hiện của từng ký tự [2458s]
bool isAnagram(string s, string t) {
    if (s.length() != t.length()) return false;
    map<char, int> mp;
    // Duyệt qua từng ký tự trong xâu s và tăng tần suất [2458s]
    for (char x : s) mp[x]++;
    // Duyệt qua từng ký tự trong xâu t và giảm tần suất
    for (char x : t) mp[x]--;
    
    // Nếu tất cả tần suất bằng 0 thì là xâu Anagram
    for (auto const& [key, val] : mp) {
        if (val != 0) return false;
    }
    return true;
}

// Hàm tính tổng các chữ số xuất hiện trong xâu ký tự [3420s]
int sumDigitsInString(string s) {
    int total = 0;
    for (char x : s) {
        if (isdigit(x)) {
            // Chuyển ký tự số sang giá trị nguyên bằng cách trừ đi '0' [3420s]
            total += (x - '0');
        }
    }
    return total;
}

int main() {
    // Xâu ký tự được đánh chỉ số từ 0 tương tự mảng ký tự [473s]
    string s1 = "python123";
    string s2 = "321python";

    // Kiểm tra tính chất Anagram
    if (isAnagram(s1, s2)) {
        cout << "Hai xau la bien the cua nhau (Anagram)" << endl;
    }

    // Tính tổng các chữ số có trong xâu [3420s]
    cout << "Tong cac chu so trong s1: " << sumDigitsInString(s1) << endl;

    return 0;
}
