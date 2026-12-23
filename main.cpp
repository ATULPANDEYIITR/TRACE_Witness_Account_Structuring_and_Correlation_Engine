#include <iostream>
#include <string_view>

namespace {
constexpr std::string_view kName = "TRACE Witness Account Structuring and Correlation Engine";
constexpr std::string_view kVersion = "1.1.0";
}

int main(int argc, char** argv) {
    if (argc == 2 && std::string_view(argv[1]) == "--version") {
        std::cout << "TRACE C++ companion " << kVersion << '\n';
        return 0;
    }
    if (argc == 2 && (std::string_view(argv[1]) == "--help" || std::string_view(argv[1]) == "-h")) {
        std::cout << kName << "\n\n"
                  << "The supported witness-account workflow is provided by the Python CLI.\n"
                  << "Run: python main.py --help\n";
        return 0;
    }
    std::cerr << "Usage: trace_cpp [--version|--help]\n";
    return 2;
}
