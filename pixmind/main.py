
from scanner import find_images


def main():
    images = find_images("C:/Users/shash/Downloads/")

    for image in images:
        print(image)


if __name__ == "__main__":
    main()
