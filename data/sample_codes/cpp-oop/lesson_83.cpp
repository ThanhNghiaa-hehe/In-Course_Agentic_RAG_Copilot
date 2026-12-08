#include <iostream>
#include <string>
#include <vector>
#include <algorithm>

using namespace std;

// Lop Student minh hoa tinh dong goi (Encapsulation)
class Student {
private:
    string id, name;
    double gpa;

public:
    // Constructor khoi tao thong tin sinh vien
    Student(string id, string name, double gpa) {
        this->id = id;
        this->name = name;
        this->gpa = gpa;
    }

    // Ham getter de truy cap thuoc tinh private tu ben ngoai
    string getId() const { return id; }
    double getGpa() const { return gpa; }

    void display() const {
        cout << id << " " << name << " " << gpa << endl;
    }
};

// Ham so sanh de sap xep theo GPA giam dan, neu bang thi ID tang dan
bool compareStudents(const Student& a, const Student& b) {
    if (a.getGpa() != b.getGpa()) {
        return a.getGpa() > b.getGpa(); // GPA giam dan
    }
    return a.getId() < b.getId(); // ID tang dan theo tu dien
}

int main() {
    int n;
    if (!(cin >> n)) return 0;
    vector<Student> ds;

    for (int i = 0; i < n; i++) {
        string id, name;
        double gpa;
        cin >> id;
        cin.ignore();
        getline(cin, name);
        cin >> gpa;
        ds.push_back(Student(id, name, gpa));
    }

    // Su dung thuat toan sap xep voi ham so sanh tuy chinh
    sort(ds.begin(), ds.end(), compareStudents);

    for (const auto& s : ds) {
        s.display();
    }

    return 0;
}
