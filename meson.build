project('waktu-solat',
  version: '1.8.1',
  license: 'GPL-3.0-or-later',
  meson_version: '>= 0.60.0',
)

python = import('python')
py_inst = python.find_installation('python3')

pkgdatadir = join_paths(get_option('prefix'), get_option('datadir'), 'waktu-solat')
fontdir = join_paths(get_option('prefix'), get_option('datadir'), 'fonts', 'waktu-solat')

# Install Python package
install_subdir('src/waktu_solat',
  install_dir: pkgdatadir,
  exclude_directories: ['__pycache__'],
)

# Install executable launcher
bin_conf = configuration_data()
bin_conf.set('PYTHON', py_inst.full_path())
bin_conf.set('PKGDATADIR', pkgdatadir)
bin_conf.set('FONTDIR', fontdir)

configure_file(
  input: 'bin/waktu-solat.in',
  output: 'waktu-solat',
  configuration: bin_conf,
  install: true,
  install_dir: get_option('bindir'),
  install_mode: 'rwxr-xr-x',
)

# Install bundled SIL OFL 1.1 variable fonts & license file
install_data([
  'data/fonts/DMSans-Variable.ttf',
  'data/fonts/Figtree-Variable.ttf',
  'data/fonts/Outfit-Variable.ttf',
  'data/fonts/PlusJakartaSans-Variable.ttf',
  'data/fonts/RedHatDisplay-Variable.ttf',
  'data/fonts/Rubik-Variable.ttf',
  'data/fonts/SpaceGrotesk-Variable.ttf',
  'data/fonts/OFL-LICENSES.txt',
], install_dir: fontdir)

# Install desktop entry & AppStream metainfo
install_data(
  'data/io.github.wariola.prayertimes.desktop',
  install_dir: join_paths(get_option('datadir'), 'applications'),
)

install_data(
  'data/io.github.wariola.prayertimes.metainfo.xml',
  install_dir: join_paths(get_option('datadir'), 'metainfo'),
)

# Install scalable & symbolic SVG icons
install_data(
  'data/icons/hicolor/scalable/apps/io.github.wariola.prayertimes.svg',
  install_dir: join_paths(get_option('datadir'), 'icons', 'hicolor', 'scalable', 'apps'),
)

install_data(
  'data/icons/hicolor/symbolic/apps/io.github.wariola.prayertimes-symbolic.svg',
  install_dir: join_paths(get_option('datadir'), 'icons', 'hicolor', 'symbolic', 'apps'),
)
