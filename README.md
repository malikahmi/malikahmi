git clone https://github.com/malikahmi/malikahmi.git
cd malikahmi

# remove the zip that got uploaded as a raw blob
git rm --cached "malikahmi-github-profile (1).zip"
rm "malikahmi-github-profile (1).zip"

# unzip the package I gave you into the repo root, overwriting README.md
unzip -o ~/Downloads/malikahmi-github-profile.zip -d /tmp/extracted
cp -r /tmp/extracted/profile-repo/. .

git add -A
git commit -m "init: self-generating profile"
git push
