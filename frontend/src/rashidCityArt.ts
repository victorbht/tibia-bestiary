import svargrond from './assets/cities/svargrond.jpg';
import libertyBay from './assets/cities/liberty-bay.jpg';
import portHope from './assets/cities/port-hope.jpg';
import ankrahmun from './assets/cities/ankrahmun.jpg';
import darashia from './assets/cities/darashia.jpg';
import edron from './assets/cities/edron.jpg';
import carlin from './assets/cities/carlin.jpg';
// User-provided illustrations, kept unchanged. Only the current city's image is rendered.
const art:Record<string,string>={'Svargrond':svargrond,'Liberty Bay':libertyBay,'Port Hope':portHope,'Ankrahmun':ankrahmun,'Darashia':darashia,'Edron':edron,'Carlin':carlin};
export function rashidCityArt(city?:string|null){return city?art[city]:undefined}
