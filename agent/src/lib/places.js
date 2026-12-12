// Cities and neighbourhoods offered by the buyer profile and the guided setup.

export const POPULAR_CITIES = ['București', 'Cluj-Napoca', 'Timișoara', 'Brașov', 'Iași', 'Constanța'];

// Only Bucharest has a metro, so a metro distance means nothing elsewhere.
export const METRO_CITIES = ['București'];

export const ZONES_BY_CITY = {
  București: [
    'Aviației',
    'Floreasca',
    'Tineretului',
    'Dristor',
    'Titan',
    'Drumul Taberei',
    'Băneasa',
    'Pipera',
    'Cotroceni',
    'Unirii',
    'Ștefan cel Mare',
    'Iancului',
    'Lujerului',
    'Militari',
    'Berceni',
    'Crângași',
  ],
  'Cluj-Napoca': ['Mărăști', 'Gheorgheni', 'Zorilor', 'Bună Ziua', 'Grigorescu', 'Mănăștur', 'Centru', 'Sopor'],
  Timișoara: ['Iosefin', 'Cetate', 'Aradului', 'Lipovei', 'Girocului', 'Braytim', 'Circumvalațiunii'],
  Brașov: ['Tractorul', 'Astra', 'Răcădău', 'Centrul Civic', 'Bartolomeu', 'Avantgarden'],
  Iași: ['Copou', 'Păcurari', 'Tătărași', 'Nicolina', 'Tudor Vladimirescu', 'Podu Roș'],
  Constanța: ['Faleză Nord', 'Tomis Nord', 'Inel II', 'Centru', 'Km 4-5', 'Mamaia Nord'],
};

// Neighbourhoods next to each Bucharest zone above: picking one in the guided
// setup suggests these, the way picking an artist suggests related ones.
export const ZONE_NEIGHBORS = {
  Aviației: ['Herăstrău', 'Floreasca', 'Pipera', 'Băneasa'],
  Floreasca: ['Dorobanți', 'Tei', 'Aviației', 'Herăstrău'],
  Tineretului: ['Timpuri Noi', 'Văcărești', 'Unirii', 'Berceni'],
  Dristor: ['Vitan', 'Titan', 'Iancului', 'Mihai Bravu'],
  Titan: ['Baba Novac', 'Dristor', 'Pantelimon', 'Vitan'],
  'Drumul Taberei': ['Ghencea', 'Militari', 'Lujerului', 'Politehnicii'],
  Băneasa: ['Bucureștii Noi', 'Aviației', 'Pipera', 'Herăstrău'],
  Pipera: ['Aviației', 'Băneasa', 'Floreasca'],
  Cotroceni: ['Eroilor', 'Politehnicii', 'Grozăvești', 'Panduri'],
  Unirii: ['Universitate', 'Tineretului', 'Timpuri Noi', 'Mihai Bravu'],
  'Ștefan cel Mare': ['Obor', 'Tei', 'Floreasca', 'Iancului'],
  Iancului: ['Mihai Bravu', 'Obor', 'Ștefan cel Mare', 'Dristor'],
  Lujerului: ['Gorjului', 'Militari', 'Drumul Taberei', 'Politehnicii'],
  Militari: ['Gorjului', 'Pacii', 'Lujerului', 'Drumul Taberei'],
  Berceni: ['Apărătorii Patriei', 'Piața Sudului', 'Văcărești', 'Tineretului'],
  Crângași: ['Giulești', 'Lujerului', 'Gara de Nord'],
};
