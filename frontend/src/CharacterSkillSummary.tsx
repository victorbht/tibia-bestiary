import {Swords} from 'lucide-react';
import {primarySkill,type CharacterSkills} from './characterProfile.mjs';
export default function CharacterSkillSummary({vocation,skills,planning=false}:{vocation?:string|null;skills?:CharacterSkills;planning?:boolean}){const skill=primarySkill(vocation,skills);if(!skill)return null;return <div className="character-skill-summary"><span><Swords size={14}/>{skill.label} <b>{skill.value}</b></span>{planning&&<small>Skill base informada · ainda não altera a classificação das hunts.</small>}</div>}
