CXX = g++

CXXFLAGS = -std=c++23 -Wall -Wextra -Wpedantic -O2
CPPFLAGS = -Iinclude

LDLIBS = -lcurl

TARGET = quetz-ai
TEST_TARGET = chat_service_test

SRC = \
	src/main.cpp \
	src/application/chat_service.cpp \
	src/infrastructure/curl_chat_gateway.cpp \
	src/presentation/terminal_chat.cpp

TEST_SRC = \
	tests/chat_service_test.cpp \
	src/application/chat_service.cpp

OBJ = $(SRC:.cpp=.o)
TEST_OBJ = $(TEST_SRC:.cpp=.o)

$(TARGET): $(OBJ)
	$(CXX) $(CXXFLAGS) -o $@ $^ $(LDLIBS)

$(TEST_TARGET): $(TEST_OBJ)
	$(CXX) $(CXXFLAGS) -o $@ $^

%.o: %.cpp
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -c $< -o $@

test: $(TEST_TARGET)
	./$(TEST_TARGET)

clean:
	rm -fv $(OBJ) $(TEST_OBJ) $(TARGET) $(TEST_TARGET)

.PHONY: test clean
