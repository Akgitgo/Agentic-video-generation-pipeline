import {AbsoluteFill, Sequence, Img, staticFile, useCurrentFrame, useVideoConfig, interpolate} from 'remotion';

const SCENES = [{"scene_id": "scene_01", "image_id": "img_06_ring_exchange", "order": 0, "start_time": 0.0, "duration": 2.8, "caption": "Img 06 Ring Exchange", "transition_in": "cut", "transition_out": "zoom", "camera_movement": "static", "narrative_beat": "arrival"}, {"scene_id": "scene_02", "image_id": "img_07_first_kiss", "order": 1, "start_time": 2.8, "duration": 2.8, "caption": "Img 07 First Kiss", "transition_in": "wipe", "transition_out": "wipe", "camera_movement": "slow_zoom_in", "narrative_beat": "build"}, {"scene_id": "scene_03", "image_id": "img_09_dance_floor", "order": 2, "start_time": 5.6, "duration": 2.8, "caption": "Img 09 Dance Floor", "transition_in": "slide", "transition_out": "zoom", "camera_movement": "static", "narrative_beat": "climax"}, {"scene_id": "scene_04", "image_id": "img_08_crowd_cheer", "order": 3, "start_time": 8.4, "duration": 2.8, "caption": "Img 08 Crowd Cheer", "transition_in": "zoom", "transition_out": "slide", "camera_movement": "slow_zoom_in", "narrative_beat": "release"}, {"scene_id": "scene_05", "image_id": "img_05_vows_closeup", "order": 4, "start_time": 11.2, "duration": 2.8, "caption": "Img 05 Vows Closeup", "transition_in": "zoom", "transition_out": "zoom", "camera_movement": "slow_zoom_out", "narrative_beat": "resolution"}, {"scene_id": "scene_06", "image_id": "img_10_candid_laugh", "order": 5, "start_time": 14.0, "duration": 2.8, "caption": "Img 10 Candid Laugh", "transition_in": "slide", "transition_out": "slide", "camera_movement": "static", "narrative_beat": "epilogue"}, {"scene_id": "scene_07", "image_id": "img_01_entrance", "order": 6, "start_time": 16.8, "duration": 2.0, "caption": "Img 01 Entrance", "transition_in": "wipe", "transition_out": "zoom", "camera_movement": "slow_zoom_out", "narrative_beat": "epilogue"}, {"scene_id": "scene_08", "image_id": "img_02_decor_detail", "order": 7, "start_time": 18.8, "duration": 2.0, "caption": "Img 02 Decor Detail", "transition_in": "zoom", "transition_out": "slide", "camera_movement": "slow_zoom_in", "narrative_beat": "epilogue"}, {"scene_id": "scene_09", "image_id": "img_03_couple_walk", "order": 8, "start_time": 20.8, "duration": 2.0, "caption": "Img 03 Couple Walk", "transition_in": "zoom", "transition_out": "zoom", "camera_movement": "slow_zoom_out", "narrative_beat": "epilogue"}, {"scene_id": "scene_10", "image_id": "img_04_ceremony_wide", "order": 9, "start_time": 22.8, "duration": 2.0, "caption": "Img 04 Ceremony Wide", "transition_in": "slide", "transition_out": "wipe", "camera_movement": "slow_zoom_out", "narrative_beat": "epilogue"}];

const CaptionOverlay: React.FC<{caption: string | null}> = ({caption}) => {
  if (!caption) return null;
  return (
    <div style={{position: 'absolute', bottom: 80, width: '100%', textAlign: 'center',
                  color: 'white', fontSize: 48, fontFamily: 'sans-serif',
                  textShadow: '0 2px 8px rgba(0,0,0,0.6)'}}>
      {caption}
    </div>
  );
};

export const FotoOwlReel: React.FC = () => {
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      {SCENES.map((scene, i) => (
        <Sequence
          key={scene.scene_id}
          from={Math.round(scene.start_time * fps)}
          durationInFrames={Math.round(scene.duration * fps)}
        >
          <Img src={staticFile(`${scene.image_id}.jpg`)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
          <CaptionOverlay caption={scene.caption} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
